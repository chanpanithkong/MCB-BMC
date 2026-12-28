"""Sign-in with the account of the organisation: OpenID Connect, authorization code with PKCE (FR-151, FR-152)."""
import base64
import hashlib
from typing import Any
from urllib.parse import urlencode, urlsplit

import jwt
from jwt import PyJWKSet

from app.core.exceptions import AppException, unprocessable
from app.models.operations import IdentityProvider
from app.services import messaging

ALGORITHMS = ["RS256", "RS384", "RS512", "PS256", "ES256", "ES384", "EdDSA"]


def refused(why: str = "This account has no approved access.") -> AppException:
    """One text for every reason: outsiders do not learn who exists here."""
    return AppException(403, "SSO_DENIED", why, "គណនីនេះមិនមានសិទ្ធិចូលប្រើទេ។")


async def _json(method: str, url: str, **kw: Any) -> dict[str, Any]:
    if urlsplit(url).scheme != "https":
        raise unprocessable("ERR_PROVIDER", "The provider must use https", "អ្នកផ្តល់សេវាត្រូវប្រើ https")
    try:
        await messaging._refuse_own_server(url)
        async with messaging.http_client() as client:
            answer = await client.request(method, url, **kw)
        if answer.status_code != 200:
            raise ValueError(f"status {answer.status_code}")
        return answer.json()
    except AppException:
        raise
    except Exception as exc:
        raise AppException(502, "ERR_PROVIDER", f"The identity provider did not answer as expected ({type(exc).__name__}).", "អ្នកផ្តល់អត្តសញ្ញាណមិនបានឆ្លើយតបត្រឹមត្រូវទេ។")


async def discover(issuer: str) -> dict[str, Any]:
    found = await _json("GET", issuer.rstrip("/") + "/.well-known/openid-configuration")
    if str(found.get("issuer", "")).rstrip("/") != issuer.rstrip("/"):
        raise unprocessable("ERR_PROVIDER", "The provider names another issuer", "អ្នកផ្តល់សេវាបញ្ជាក់ឈ្មោះអ្នកចេញផ្សេង")
    if any(not str(found.get(k, "")).startswith("https://") for k in ("authorization_endpoint", "token_endpoint", "jwks_uri")):
        raise unprocessable("ERR_PROVIDER", "The provider lacks an endpoint for sign-in", "អ្នកផ្តល់សេវាខ្វះចំណុចចូលប្រើ")
    if "S256" not in (found.get("code_challenge_methods_supported") or ["S256"]):
        raise unprocessable("ERR_PROVIDER", "The provider does not support PKCE", "អ្នកផ្តល់សេវាមិនគាំទ្រ PKCE")
    return found


def challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


async def start_url(provider: IdentityProvider, redirect_uri: str, state: str, nonce: str, verifier: str) -> str:
    found = await discover(provider.issuer)
    return found["authorization_endpoint"] + ("&" if "?" in found["authorization_endpoint"] else "?") + urlencode({
        "response_type": "code", "client_id": provider.client_ref, "redirect_uri": redirect_uri, "scope": "openid", "state": state, "nonce": nonce,
        "code_challenge": challenge(verifier), "code_challenge_method": "S256"})


async def verified_subject(provider: IdentityProvider, code: str, redirect_uri: str, nonce: str, verifier: str) -> str:
    """Exchanges the code and checks signature, issuer, audience, time and nonce. Returns the stable subject only."""
    found = await discover(provider.issuer)
    answer = await _json("POST", found["token_endpoint"], data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri, "client_id": provider.client_ref, "code_verifier": verifier})
    keys = PyJWKSet.from_dict(await _json("GET", found["jwks_uri"])).keys
    token = str(answer.get("id_token", ""))
    try:
        head = jwt.get_unverified_header(token)
        key = next(k for k in keys if k.key_id == head.get("kid") or len(keys) == 1)
        if head.get("alg") not in ALGORITHMS:
            raise ValueError("algorithm")
        claims = jwt.decode(token, key.key, algorithms=[head["alg"]], audience=provider.client_ref, issuer=found["issuer"], options={"require": ["exp", "iat", "sub", "aud", "iss"]}, leeway=30)
    except Exception:
        raise refused("The answer of the identity provider is not valid.")
    if claims.get("nonce") != nonce:
        raise refused("The answer of the identity provider is not valid.")
    if provider.allowed_groups and not set(provider.allowed_groups) & set(claims.get("groups") or []):
        raise refused()
    return str(claims["sub"])
