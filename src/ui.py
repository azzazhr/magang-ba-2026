import html

import streamlit as st


def inject_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --ink: #0F172A;
            --muted: #64748B;
            --line: rgba(148, 163, 184, 0.22);
            --surface: rgba(255, 255, 255, 0.86);
            --primary: #2563EB;
            --primary-2: #4F46E5;
            --accent: #06B6D4;
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, sans-serif;
        }

        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at 8% 0%, rgba(37, 99, 235, 0.10), transparent 32%),
                radial-gradient(circle at 92% 4%, rgba(6, 182, 212, 0.10), transparent 28%),
                #F4F7FB;
        }

        [data-testid="stMain"] { background: transparent; }
        [data-testid="stHeader"] {
            background: rgba(244, 247, 251, 0.82);
            backdrop-filter: blur(12px);
        }
        #MainMenu, footer { visibility: hidden; }

        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3rem;
            max-width: 1320px;
        }

        h1, h2, h3, h4 {
            color: var(--ink);
            letter-spacing: -0.02em;
        }
        h2 { font-size: 1.45rem; margin-top: 1.1rem; }
        h3 { font-size: 1.15rem; }
        p { color: #334155; }

        /* Hero header */
        .app-hero {
            position: relative;
            overflow: hidden;
            border-radius: 24px;
            padding: 2rem 2.2rem;
            margin-bottom: 1.5rem;
            background: linear-gradient(135deg, #0B1220 0%, #162A54 48%, #2563EB 100%);
            box-shadow: 0 20px 50px rgba(15, 23, 42, 0.20);
            color: #fff;
        }
        .app-hero::before,
        .app-hero::after {
            content: "";
            position: absolute;
            border-radius: 50%;
            filter: blur(2px);
            pointer-events: none;
        }
        .app-hero::before {
            width: 280px; height: 280px; right: -70px; top: -110px;
            background: radial-gradient(circle, rgba(34, 211, 238, 0.35), transparent 70%);
        }
        .app-hero::after {
            width: 240px; height: 240px; left: 35%; bottom: -150px;
            background: radial-gradient(circle, rgba(129, 140, 248, 0.30), transparent 70%);
        }
        .app-hero-badge {
            position: relative;
            z-index: 1;
            display: inline-block;
            padding: 0.32rem 0.75rem;
            border-radius: 999px;
            border: 1px solid rgba(186, 230, 253, 0.35);
            background: rgba(255, 255, 255, 0.10);
            color: #BAE6FD;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .app-hero h1 {
            position: relative;
            z-index: 1;
            color: #fff !important;
            font-size: clamp(1.65rem, 3vw, 2.45rem);
            line-height: 1.18;
            margin: 0.65rem 0 0.45rem;
            font-weight: 800;
        }
        .app-hero p {
            position: relative;
            z-index: 1;
            color: #DBEAFE;
            max-width: 860px;
            margin: 0;
            font-size: 0.98rem;
            line-height: 1.7;
        }
        .app-hero-icon {
            position: relative;
            z-index: 1;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 46px;
            height: 46px;
            margin-right: 0.65rem;
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.12);
            border: 1px solid rgba(255, 255, 255, 0.18);
            font-size: 1.35rem;
            vertical-align: middle;
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B1220 0%, #0F1D37 55%, #102B4C 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #F8FAFC !important;
        }
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown {
            color: #E2E8F0;
        }
        [data-testid="stSidebarNav"] {
            background: transparent;
            padding-top: 0.6rem;
        }
        [data-testid="stSidebarNav"] a {
            border-radius: 12px;
            margin: 2px 10px;
            padding: 8px 12px;
            color: #CBD5E1 !important;
            transition: all 0.15s ease;
        }
        [data-testid="stSidebarNav"] a:hover {
            background: rgba(56, 189, 248, 0.13);
            color: #fff !important;
            transform: translateX(2px);
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background: linear-gradient(90deg, rgba(56, 189, 248, 0.22), rgba(99, 102, 241, 0.18));
            color: #fff !important;
            box-shadow: inset 0 0 0 1px rgba(125, 211, 252, 0.25);
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="input"] > div,
        [data-testid="stSidebar"] textarea {
            background: rgba(255, 255, 255, 0.06) !important;
            border-color: rgba(148, 163, 184, 0.24) !important;
            color: #F1F5F9 !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] input {
            color: #F8FAFC !important;
        }
        [data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {
            background: linear-gradient(135deg, #2563EB, #06B6D4) !important;
            color: #fff !important;
            border-radius: 8px;
        }

        /* Buttons & page links */
        .stButton > button,
        .stDownloadButton > button,
        [data-testid="stFormSubmitButton"] > button {
            border-radius: 12px !important;
            border: 1px solid rgba(37, 99, 235, 0.18) !important;
            background: linear-gradient(135deg, #2563EB 0%, #4F46E5 100%) !important;
            color: #fff !important;
            font-weight: 600 !important;
            padding: 0.55rem 1.1rem !important;
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22) !important;
            transition: transform 0.15s ease, box-shadow 0.15s ease !important;
        }
        .stButton > button:hover,
        .stDownloadButton > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 12px 26px rgba(37, 99, 235, 0.30) !important;
            color: #fff !important;
        }
        .stButton button p,
        .stDownloadButton button p,
        [data-testid="stFormSubmitButton"] button p {
            color: #fff !important;
        }
        a.stPageLink {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            margin-top: 0.35rem;
            padding: 0.42rem 0.8rem;
            border-radius: 10px;
            background: rgba(37, 99, 235, 0.10);
            border: 1px solid rgba(37, 99, 235, 0.16);
            color: #1D4ED8 !important;
            font-size: 0.86rem;
            font-weight: 600;
            text-decoration: none !important;
            transition: all 0.15s ease;
        }
        a.stPageLink:hover {
            background: linear-gradient(135deg, #2563EB, #4F46E5);
            color: #fff !important;
            transform: translateY(-1px);
        }

        /* Metrics */
        [data-testid="stMetric"] {
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1rem 1.1rem;
            box-shadow: 0 10px 30px rgba(15, 23, 42, 0.05);
            backdrop-filter: blur(6px);
            height: 100%;
        }
        [data-testid="stMetricLabel"] {
            color: #64748B !important;
            font-weight: 600;
            font-size: 0.76rem !important;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        [data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-weight: 800;
            font-size: 1.65rem !important;
        }

        /* Tabs */
        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 0.35rem;
            background: rgba(255, 255, 255, 0.78);
            padding: 0.35rem;
            border-radius: 14px;
            border: 1px solid var(--line);
            width: fit-content;
        }
        [data-testid="stTabs"] [data-baseweb="tab"] {
            border-radius: 10px;
            padding: 0.5rem 1rem;
            color: #64748B;
            font-weight: 600;
            background: transparent;
        }
        [data-testid="stTabs"] [aria-selected="true"] {
            background: linear-gradient(135deg, #2563EB, #4F46E5) !important;
            color: #fff !important;
        }
        [data-testid="stTabs"] [aria-selected="true"] p { color: #fff !important; }
        [data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none; }

        /* Forms, inputs, alerts, expanders */
        [data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.84);
            border: 1px solid var(--line);
            border-radius: 20px;
            padding: 1.25rem 1.3rem;
            box-shadow: 0 12px 34px rgba(15, 23, 42, 0.05);
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-testid="stForm"] [data-baseweb="select"] > div,
        [data-testid="stForm"] textarea {
            border-radius: 12px !important;
        }
        [data-testid="stTextInput"] label,
        [data-testid="stNumberInput"] label,
        [data-testid="stSelectbox"] label,
        [data-testid="stRadio"] label,
        [data-testid="stFileUploader"] label {
            font-weight: 600;
            color: #334155;
        }
        [data-testid="stAlert"] {
            border-radius: 14px;
            border: none;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stExpander"] {
            border-radius: 14px;
            border: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.72);
            overflow: hidden;
        }
        [data-testid="stDataFrame"] {
            border-radius: 16px;
            overflow: hidden;
            border: 1px solid var(--line);
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.06);
        }
        [data-testid="stFileUploaderDropzone"] {
            border-radius: 16px;
            border: 1.5px dashed rgba(37, 99, 235, 0.35);
            background: rgba(239, 246, 255, 0.65);
        }

        /* Home cards */
        .section-kicker {
            display: inline-block;
            margin: 0.4rem 0 0.2rem;
            color: #2563EB;
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.10em;
            text-transform: uppercase;
        }
        .section-title {
            margin: 0 0 1rem;
            font-size: 1.45rem;
            font-weight: 800;
            color: var(--ink);
        }
        .feature-card {
            background: rgba(255, 255, 255, 0.90);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1.1rem 1.15rem;
            min-height: 158px;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.05);
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        .feature-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 16px 36px rgba(37, 99, 235, 0.12);
        }
        .feature-icon {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 42px;
            height: 42px;
            margin-bottom: 0.65rem;
            border-radius: 12px;
            background: linear-gradient(135deg, rgba(37, 99, 235, 0.12), rgba(6, 182, 212, 0.14));
            font-size: 1.3rem;
        }
        .feature-card h4 {
            margin: 0 0 0.35rem;
            font-size: 1rem;
            color: var(--ink);
            font-weight: 700;
        }
        .feature-card p {
            margin: 0;
            color: var(--muted);
            font-size: 0.85rem;
            line-height: 1.55;
        }
        .flow-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 0.6rem;
            margin: 0.4rem 0 1.4rem;
        }
        .flow-step {
            flex: 1 1 150px;
            padding: 0.75rem 0.9rem;
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid var(--line);
            color: #334155;
            font-size: 0.84rem;
            font-weight: 600;
        }
        .flow-step span {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 22px;
            height: 22px;
            margin-right: 0.45rem;
            border-radius: 999px;
            background: linear-gradient(135deg, #2563EB, #06B6D4);
            color: #fff;
            font-size: 0.72rem;
        }
        .app-footer {
            margin-top: 2.2rem;
            padding-top: 1rem;
            border-top: 1px solid var(--line);
            color: #94A3B8;
            font-size: 0.8rem;
            text-align: center;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str = "", badge: str = "") -> None:
    badge_html = (
        f'<div class="app-hero-badge">{html.escape(badge)}</div>' if badge else ""
    )
    subtitle_html = (
        f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    )
    st.markdown(
        f"""
        <div class="app-hero">
            {badge_html}
            <h1>{html.escape(title)}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def feature_card(icon: str, title: str, description: str, link: str, link_label: str = "Buka fitur →") -> None:
    st.markdown(
        f"""
        <div class="feature-card">
            <div class="feature-icon">{html.escape(icon)}</div>
            <h4>{html.escape(title)}</h4>
            <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    try:
        st.page_link(link, label=link_label)
    except Exception:
        pass
