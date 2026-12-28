"""Published demo accounts, two where the SRS asks for a second person. They work only with ALLOW_DEMO_LOGINS=true."""

# (login name, password, role code or None for the installation administrator, English name, Khmer name, division, position)
SEED_USERS = [
    ("admin", "Admin@2026!", None, "Installation Administrator", "អ្នកគ្រប់គ្រងការដំឡើង", "Information technology", "Installation administrator"),
    ("administrator", "Administrator@2026!", "ADMINISTRATOR", "Sok Dara", "សុខ ដារ៉ា", "Administration", "Administrator"),
    ("registrar", "Registrar@2026!", "REGISTRAR", "Chea Bopha", "ជា បុប្ផា", "Registry", "Registrar"),
    ("intake", "Intake@2026!", "INTAKE_CLERK", "Chan Sreypov", "ចាន់ ស្រីពៅ", "Counter", "Intake clerk"),
    ("reviewer", "Reviewer@2026!", "REVIEWER", "Meas Vuthy", "មាស វុទ្ធី", "Licensing", "Reviewer"),
    ("approver", "Approver@2026!", "APPROVER", "Prak Sophea", "ប្រាក់ សុភា", "Licensing", "Approver"),
    ("analyst", "Analyst@2026!", "ANALYST", "Lim Kosal", "លឹម កុសល", "Reporting", "Analyst"),
    ("migration", "Migration@2026!", "MIGRATION_LEAD", "Heng Rith", "ហេង រិទ្ធ", "Information technology", "Migration lead"),
    ("auditor", "Auditor@2026!", "AUDITOR", "Nuon Channary", "នួន ចាន់ណារី", "Audit", "Auditor"),
    ("auditor2", "Auditor2@2026!", "AUDITOR", "Keo Samnang", "កែវ សំណាង", "Audit", "Auditor"),
    ("policy", "Policy@2026!", "POLICY_MANAGER", "Tep Monika", "ទេព មុនីកា", "Policy", "Policy manager"),
    ("language", "Language@2026!", "LOCALIZATION_LEAD", "Ros Chenda", "រស់ ចិន្តា", "Languages", "Localization lead"),
    ("privacy", "Privacy@2026!", "PRIVACY_OFFICER", "Yim Sovann", "យឹម សុវណ្ណ", "Privacy", "Privacy officer"),
    ("privacy2", "Privacy2@2026!", "PRIVACY_OFFICER", "Oum Leakena", "អ៊ុំ លក្ខិណា", "Privacy", "Privacy officer"),
    ("operations", "Operations@2026!", "OPERATIONS_LEAD", "Seng Piseth", "សេង ពិសិដ្ឋ", "Operations", "Operations lead"),
    ("operations2", "Operations2@2026!", "OPERATIONS_LEAD", "Kim Ratana", "គឹម រតនា", "Operations", "Operations lead"),
]
