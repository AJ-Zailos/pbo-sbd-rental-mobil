"""
Design Tokens & Stylesheet Builder (Anti-Slop GUI Design):
- Default Light Mode (`chalk` #F7F8F7, `paper` #FFFFFF, `asphalt` #181D1B, `forest-dispatch` #1F5C48)
- Dark Mode support (`#131715`, `#1A201D`, `#EAEFED`, `#4BA687`)
- Typography hierarchy (`Instrument Sans` / `Segoe UI` + `JetBrains Mono` / `Consolas` untuk plat, NIK, & SQL)
- Tanpa bayangan kartu berulang, tanpa gradien dekoratif, pemisahan ruang dengan garis 1px & lapisan tonal.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ThemeTokens:
    name: str
    bg: str
    surface: str
    surface_alt: str
    sidebar_bg: str
    sidebar_text: str
    sidebar_muted: str
    sidebar_active_bg: str
    text: str
    text_muted: str
    border: str
    accent: str
    accent_hover: str
    accent_fg: str
    code_bg: str
    code_fg: str
    status_avail_bg: str
    status_avail_fg: str
    status_warn_bg: str
    status_warn_fg: str
    status_info_bg: str
    status_info_fg: str
    status_err_bg: str
    status_err_fg: str


LIGHT_THEME = ThemeTokens(
    name="light",
    bg="#F7F8F7",
    surface="#FFFFFF",
    surface_alt="#EFF2F0",
    sidebar_bg="#18221F",
    sidebar_text="#F2F5F4",
    sidebar_muted="#99A8A3",
    sidebar_active_bg="#1F5C48",
    text="#181D1B",
    text_muted="#55615C",
    border="#D6DDD9",
    accent="#1F5C48",
    accent_hover="#184939",
    accent_fg="#FFFFFF",
    code_bg="#18221F",
    code_fg="#E7EFEA",
    status_avail_bg="#E4F2EC",
    status_avail_fg="#174A39",
    status_warn_bg="#FEF3C7",
    status_warn_fg="#854D0E",
    status_info_bg="#E0ECFF",
    status_info_fg="#1E40AF",
    status_err_bg="#FEE2E2",
    status_err_fg="#991B1B",
)

DARK_THEME = ThemeTokens(
    name="dark",
    bg="#131715",
    surface="#1A201D",
    surface_alt="#222926",
    sidebar_bg="#0F1311",
    sidebar_text="#EAEFED",
    sidebar_muted="#8A9993",
    sidebar_active_bg="#265A48",
    text="#EAEFED",
    text_muted="#96A39D",
    border="#2E3833",
    accent="#4BA687",
    accent_hover="#3C8D71",
    accent_fg="#0E1713",
    code_bg="#0F1311",
    code_fg="#DCE7E2",
    status_avail_bg="#1B3A2F",
    status_avail_fg="#7CD4B5",
    status_warn_bg="#3B2E12",
    status_warn_fg="#FCD34D",
    status_info_bg="#172A4A",
    status_info_fg="#93C5FD",
    status_err_bg="#3F1919",
    status_err_fg="#FCA5A5",
)


def build_qss(t: ThemeTokens) -> str:
    """Membangun QSS terpusat dari token warna aktif."""
    return f"""
    QMainWindow, QWidget {{
        background-color: {t.bg};
        color: {t.text};
        font-family: "Instrument Sans", "Segoe UI", system-ui, sans-serif;
        font-size: 13px;
    }}

    /* Sidebar Navigation Rail */
    QFrame#SidebarRail {{
        background-color: {t.sidebar_bg};
        border-right: 1px solid {t.border};
    }}
    QLabel#BrandTitle {{
        color: {t.sidebar_text};
        font-size: 16px;
        font-weight: 700;
        background: transparent;
    }}
    QLabel#BrandSubtitle {{
        color: {t.sidebar_muted};
        font-size: 11px;
        background: transparent;
    }}
    QLabel#SidebarSectionLabel {{
        color: {t.sidebar_muted};
        font-size: 11px;
        font-weight: 600;
        background: transparent;
        padding-top: 6px;
    }}
    QPushButton#NavButton {{
        background-color: transparent;
        color: {t.sidebar_text};
        text-align: left;
        padding: 9px 12px;
        border: none;
        border-radius: 4px;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#NavButton:hover {{
        background-color: rgba(255, 255, 255, 0.08);
    }}
    QPushButton#NavButton[active="true"] {{
        background-color: {t.sidebar_active_bg};
        color: #FFFFFF;
        font-weight: 600;
    }}
    QComboBox#SidebarCombo, QPushButton#SidebarUtilityBtn {{
        background-color: rgba(255, 255, 255, 0.07);
        color: {t.sidebar_text};
        border: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 4px;
        padding: 6px 10px;
        font-size: 12px;
    }}
    QPushButton#SidebarUtilityBtn:hover {{
        background-color: rgba(255, 255, 255, 0.14);
    }}

    /* Page Headings & Operational Strip */
    QLabel#PageTitle {{
        font-size: 20px;
        font-weight: 700;
        color: {t.text};
        background: transparent;
    }}
    QLabel#PageSubtitle {{
        font-size: 13px;
        color: {t.text_muted};
        background: transparent;
    }}
    QFrame#OperationalStrip {{
        background-color: {t.surface};
        border: 1px solid {t.border};
        border-radius: 6px;
    }}
    QFrame#WorkPanel {{
        background-color: {t.surface};
        border: 1px solid {t.border};
        border-radius: 6px;
    }}
    QLabel#SectionHeading {{
        font-size: 14px;
        font-weight: 700;
        color: {t.text};
        background: transparent;
    }}
    QLabel#FieldLabel {{
        font-size: 12px;
        font-weight: 600;
        color: {t.text_muted};
        background: transparent;
    }}
    QLabel#MonoBadge {{
        font-family: "JetBrains Mono", "Consolas", monospace;
        font-size: 12px;
        font-weight: 600;
        background-color: {t.surface_alt};
        color: {t.text};
        border: 1px solid {t.border};
        border-radius: 3px;
        padding: 3px 8px;
    }}

    /* Inputs & Controls */
    QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox {{
        background-color: {t.surface};
        color: {t.text};
        border: 1px solid {t.border};
        border-radius: 4px;
        padding: 6px 9px;
        min-height: 20px;
    }}
    QLineEdit:focus, QComboBox:focus, QDateEdit:focus {{
        border: 1px solid {t.accent};
    }}

    /* Buttons */
    QPushButton#PrimaryBtn {{
        background-color: {t.accent};
        color: {t.accent_fg};
        border: none;
        border-radius: 4px;
        padding: 8px 14px;
        font-weight: 600;
        min-height: 20px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {t.accent_hover};
    }}
    QPushButton#SecondaryBtn {{
        background-color: {t.surface_alt};
        color: {t.text};
        border: 1px solid {t.border};
        border-radius: 4px;
        padding: 7px 12px;
        font-weight: 500;
    }}
    QPushButton#SecondaryBtn:hover {{
        border-color: {t.accent};
    }}
    QPushButton#DangerBtn {{
        background-color: transparent;
        color: {t.status_err_fg};
        border: 1px solid {t.status_err_fg};
        border-radius: 4px;
        padding: 7px 12px;
        font-weight: 600;
    }}
    QPushButton#DangerBtn:hover {{
        background-color: {t.status_err_bg};
    }}

    /* Tables */
    QTableWidget {{
        background-color: {t.surface};
        color: {t.text};
        border: 1px solid {t.border};
        border-radius: 6px;
        gridline-color: {t.border};
        selection-background-color: {t.surface_alt};
        selection-color: {t.text};
    }}
    QHeaderView::section {{
        background-color: {t.surface_alt};
        color: {t.text_muted};
        font-weight: 600;
        font-size: 12px;
        padding: 7px 10px;
        border: none;
        border-bottom: 1px solid {t.border};
        border-right: 1px solid {t.border};
    }}

    /* Code & SQL Viewer */
    QPlainTextEdit#CodeEditor {{
        background-color: {t.code_bg};
        color: {t.code_fg};
        border: 1px solid {t.border};
        border-radius: 6px;
        font-family: "JetBrains Mono", "Consolas", monospace;
        font-size: 12px;
        padding: 10px;
    }}

    QStatusBar {{
        background-color: {t.surface};
        color: {t.text_muted};
        border-top: 1px solid {t.border};
        font-size: 12px;
    }}
    """
