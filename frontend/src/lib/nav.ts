// Navigation of the SRS (Section 14 and Appendix E). Labels are English; Khmer comes from lib/locales/km.json via tr().
// `module` is a key of backend app/core/rbac.py MODULES; `letter` is the right a person needs (V when missing).
import type { LucideIcon } from "lucide-react";
import {
  Activity, ArrowRightLeft, BadgeCheck, Bell, BookOpen, Building, Building2, CalendarDays, ClipboardCheck, Coins, Database, Eraser, FileBarChart, FileCheck, FileClock, FileInput, FileLock,
  Fingerprint, GitCompare, Globe, HeartPulse, History, Hourglass, Home, KeyRound, Languages, LayoutDashboard, Link2, ListTree, Map, MapPin, MonitorSmartphone, Rows3, Scale, ScrollText,
  Briefcase, CalendarRange, ClipboardList, Contact, CopyCheck, FilePlus2, IdCard, ListChecks, MapPinned, Paperclip, Signpost, SpellCheck, Stamp, Store as StoreIcon, Truck,
  ArrowRightCircle, Ban, CalendarCheck, ClipboardPen, Diff, FileBadge, Gavel, ListOrdered, Mail, MessageSquareQuote, PencilLine, RefreshCw, Replace, SearchX, UserCheck,
  Award, CalendarFold, Copy, FileDown, LayoutTemplate, Printer, Receipt, Sigma, Snowflake, TableProperties,
  Send, Server, Settings, ShieldAlert, ShieldCheck, Siren, Trash2, UserCog, Users,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  module: string;
  letter?: string;
}

export interface NavGroup {
  key: string;
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    key: "main",
    label: "Main",
    items: [
      { href: "/", label: "Dashboard", icon: LayoutDashboard, module: "dashboard" },
      { href: "/reports", label: "Reports", icon: FileBarChart, module: "dashboard" },
    ],
  },
  {
    key: "geo",
    label: "Administrative geography",
    items: [
      { href: "/provinces", label: "Provinces", icon: Map, module: "geo" },
      { href: "/districts", label: "Districts", icon: MapPin, module: "geo" },
      { href: "/communes", label: "Communes", icon: Building, module: "geo" },
      { href: "/villages", label: "Villages", icon: Home, module: "geo" },
      { href: "/geo-changes", label: "Geo changes", icon: ArrowRightLeft, module: "geo" },
    ],
  },
  {
    key: "cus",
    label: "Applicant register",
    items: [
      { href: "/customers", label: "Customers", icon: Contact, module: "cus" },
      { href: "/identities", label: "Identities", icon: IdCard, module: "cus" },
      { href: "/addresses", label: "Addresses", icon: Signpost, module: "cus" },
      { href: "/aliases", label: "Aliases", icon: SpellCheck, module: "cus" },
      { href: "/duplicate-cases", label: "Duplicate cases", icon: CopyCheck, module: "cus" },
    ],
  },
  {
    key: "sit",
    label: "Business premises",
    items: [
      { href: "/companies", label: "Companies", icon: Briefcase, module: "sit" },
      { href: "/stores", label: "Stores", icon: StoreIcon, module: "sit" },
      { href: "/site-addresses", label: "Site addresses", icon: MapPinned, module: "sit" },
      { href: "/site-changes", label: "Site changes", icon: Truck, module: "sit" },
      { href: "/site-checks", label: "Site checks", icon: ClipboardList, module: "sit" },
    ],
  },
  {
    key: "app",
    label: "Application intake",
    items: [
      { href: "/applications", label: "Applications", icon: FilePlus2, module: "app" },
      { href: "/evidence", label: "Evidence", icon: Paperclip, module: "app" },
      { href: "/submissions", label: "Submissions", icon: Stamp, module: "app" },
      { href: "/requirements", label: "Requirements", icon: ListChecks, module: "app" },
      { href: "/operation-years", label: "Operation years", icon: CalendarRange, module: "app" },
    ],
  },
  {
    key: "rev",
    label: "Case review",
    items: [
      { href: "/assignments", label: "Assignments", icon: ClipboardPen, module: "rev" },
      { href: "/findings", label: "Findings", icon: SearchX, module: "rev" },
      { href: "/corrections", label: "Corrections", icon: PencilLine, module: "rev" },
      { href: "/recommendations", label: "Recommendations", icon: MessageSquareQuote, module: "rev" },
      { href: "/decisions", label: "Decisions", icon: Gavel, module: "rev" },
    ],
  },
  {
    key: "lic",
    label: "Licence letters",
    items: [
      { href: "/letters", label: "Letters", icon: Mail, module: "lic" },
      { href: "/number-series", label: "Number series", icon: ListOrdered, module: "lic" },
      { href: "/letter-snapshots", label: "Letter snapshots", icon: FileBadge, module: "lic" },
      { href: "/voids", label: "Voids", icon: Ban, module: "lic" },
      { href: "/replacements", label: "Replacements", icon: Replace, module: "lic" },
    ],
  },
  {
    key: "ren",
    label: "Annual renewal",
    items: [
      { href: "/renewals", label: "Renewals", icon: RefreshCw, module: "ren" },
      { href: "/eligibility", label: "Eligibility", icon: UserCheck, module: "ren" },
      { href: "/year-links", label: "Year links", icon: CalendarCheck, module: "ren" },
      { href: "/renewal-diffs", label: "Renewal differences", icon: Diff, module: "ren" },
      { href: "/successions", label: "Successions", icon: ArrowRightCircle, module: "ren" },
    ],
  },
  {
    key: "doc",
    label: "Document production",
    items: [
      { href: "/templates", label: "Templates", icon: LayoutTemplate, module: "doc" },
      { href: "/certificates", label: "Certificates", icon: Award, module: "doc" },
      { href: "/receipts", label: "Receipts", icon: Receipt, module: "doc" },
      { href: "/print-jobs", label: "Print jobs", icon: Printer, module: "doc" },
      { href: "/reprints", label: "Reprints", icon: Copy, module: "doc" },
    ],
  },
  {
    key: "rpt",
    label: "Monthly reporting",
    items: [
      { href: "/periods", label: "Periods", icon: CalendarFold, module: "rpt" },
      { href: "/district-totals", label: "District totals", icon: Sigma, module: "rpt" },
      { href: "/monthly-rows", label: "Monthly rows", icon: TableProperties, module: "rpt" },
      { href: "/report-runs", label: "Report runs", icon: Snowflake, module: "rpt" },
      { href: "/exports", label: "Exports", icon: FileDown, module: "rpt" },
    ],
  },
  // __MODULE_NAV_GROUPS__
  {
    key: "jur",
    label: "Jurisdiction policies",
    items: [
      { href: "/jurisdictions", label: "Jurisdictions", icon: Globe, module: "jur" },
      { href: "/policy-versions", label: "Policy versions", icon: BookOpen, module: "jur" },
      { href: "/licence-classes", label: "Licence classes", icon: BadgeCheck, module: "jur" },
      { href: "/territories", label: "Territories", icon: ListTree, module: "jur" },
      { href: "/case-policies", label: "Case policies", icon: Scale, module: "jur" },
    ],
  },
  {
    key: "loc",
    label: "Languages and formats",
    items: [
      { href: "/locale-packs", label: "Locale packs", icon: Languages, module: "loc" },
      { href: "/name-forms", label: "Name forms", icon: Fingerprint, module: "loc" },
      { href: "/format-profiles", label: "Format profiles", icon: CalendarDays, module: "loc" },
      { href: "/currency-rules", label: "Currency rules", icon: Coins, module: "loc" },
      { href: "/template-reviews", label: "Template reviews", icon: FileCheck, module: "loc" },
    ],
  },
  {
    key: "gov",
    label: "Privacy and data governance",
    items: [
      { href: "/data-policies", label: "Data policies", icon: FileLock, module: "gov" },
      { href: "/residency-rules", label: "Residency rules", icon: Database, module: "gov" },
      { href: "/privacy-cases", label: "Privacy cases", icon: ShieldAlert, module: "gov" },
      { href: "/disclosures", label: "Disclosures", icon: Send, module: "gov" },
      { href: "/erasure-jobs", label: "Erasure jobs", icon: Eraser, module: "gov" },
    ],
  },
  {
    key: "aud",
    label: "Oversight and retention",
    items: [
      { href: "/events", label: "Events", icon: Activity, module: "aud" },
      { href: "/audit-logs", label: "Change log", icon: ScrollText, module: "aud" },
      { href: "/access-reviews", label: "Access reviews", icon: ClipboardCheck, module: "aud" },
      { href: "/holds", label: "Holds", icon: Hourglass, module: "aud" },
      { href: "/retention-rules", label: "Retention rules", icon: FileClock, module: "aud" },
      { href: "/disposals", label: "Disposals", icon: Trash2, module: "aud" },
    ],
  },
  {
    key: "mig",
    label: "Access migration",
    items: [
      { href: "/batches", label: "Batches", icon: FileInput, module: "mig" },
      { href: "/source-rows", label: "Source rows", icon: Rows3, module: "mig" },
      { href: "/crosswalks", label: "Crosswalks", icon: Link2, module: "mig" },
      { href: "/exceptions", label: "Exceptions", icon: ShieldAlert, module: "mig" },
      { href: "/reconciliations", label: "Reconciliations", icon: GitCompare, module: "mig" },
    ],
  },
  {
    key: "ops",
    label: "Enterprise operations",
    items: [
      { href: "/identity-providers", label: "Identity providers", icon: KeyRound, module: "ops" },
      { href: "/provisioning-events", label: "Provisioning events", icon: UserCog, module: "ops" },
      { href: "/service-sites", label: "Service sites", icon: Server, module: "ops" },
      { href: "/recovery-runs", label: "Recovery runs", icon: HeartPulse, module: "ops" },
      { href: "/incident-records", label: "Incident records", icon: Siren, module: "ops" },
    ],
  },
  {
    key: "iam",
    label: "Staff access",
    items: [
      { href: "/tenants", label: "Tenants", icon: Building2, module: "iam" },
      { href: "/users", label: "Users", icon: Users, module: "iam" },
      { href: "/roles", label: "Roles", icon: ShieldCheck, module: "iam" },
      { href: "/grants", label: "Grants", icon: KeyRound, module: "iam" },
      { href: "/sessions", label: "Sessions", icon: MonitorSmartphone, module: "iam" },
      { href: "/login-history", label: "Sign-in history", icon: History, module: "iam", letter: "M" },
    ],
  },
  {
    key: "admin",
    label: "System",
    items: [
      { href: "/notifications", label: "Notifications", icon: Bell, module: "notifications" },
      { href: "/settings", label: "Settings", icon: Settings, module: "settings" },
    ],
  },
];

// Quick-create menu in the top bar. Each page opens its form when `?create=1` is present.
export const QUICK_ACTIONS: { path: string; label: string }[] = [
  { path: "customers", label: "New applicant" },
  { path: "applications", label: "New application" },
  { path: "stores", label: "New store" },
  { path: "certificates", label: "New certificate" },
  { path: "periods", label: "New period" },
  { path: "users", label: "New user" },
  { path: "provinces", label: "New province" },
  { path: "policy-versions", label: "New policy version" },
  { path: "name-forms", label: "New name form" },
  { path: "locale-packs", label: "New locale pack" },
  { path: "privacy-cases", label: "New privacy case" },
  { path: "holds", label: "New hold" },
  { path: "access-reviews", label: "New access review" },
  { path: "incident-records", label: "New incident" },
];
