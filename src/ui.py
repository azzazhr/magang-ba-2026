import html

import streamlit as st
import streamlit.components.v1 as components

MOBILE_NAV_ALL = [
    ("Home.py", "Beranda", "🏠"),
    ("pages/1_Impor.py", "Impor Data", "📥"),
    ("pages/7_Koleksi_data.py", "Koleksi Data", "🕸️"),
    ("pages/2_Data.py", "Eksplorasi Data", "🔍"),
    ("pages/3_Analisis.py", "Analisis Sentimen", "🤖"),
    ("pages/4_Verifikasi.py", "Verifikasi", "✅"),
    ("pages/5_Dashboard.py", "Dashboard", "📊"),
    ("pages/6_Ekspor.py", "Ekspor Data", "📤"),
]


def inject_css(has_sidebar: bool = False) -> None:
    sidebar_css = """
        @media (max-width: 768px) {
            [data-testid="stExpandSidebarButton"] {
                position: fixed !important;
                top: 0.5rem !important;
                right: 0.65rem !important;
                left: auto !important;
                z-index: 999998 !important;
                display: inline-flex !important;
                align-items: center !important;
                justify-content: center !important;
                width: auto !important;
                height: 42px !important;
                min-height: 42px;
                padding: 0 0.85rem !important;
                border: 1px solid rgba(37, 99, 235, 0.20) !important;
                border-radius: 12px !important;
                background: rgba(255, 255, 255, 0.92) !important;
                box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12) !important;
                -webkit-backdrop-filter: blur(10px);
                backdrop-filter: blur(10px);
            }
            [data-testid="stExpandSidebarButton"] span,
            [data-testid="stExpandSidebarButton"] svg,
            [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"] {
                display: none !important;
            }
            [data-testid="stExpandSidebarButton"]::after {
                content: "Filter";
                margin: 0;
                color: #1D4ED8;
                font-size: 0.84rem;
                font-weight: 700;
                line-height: 1;
            }
            body:has([data-testid="stSidebar"][aria-expanded="true"]) .st-key-mobile_top_nav,
            body:has([data-testid="stSidebar"][aria-expanded="true"]) [data-testid="stExpandSidebarButton"] {
                display: none !important;
            }
        }
    """ if has_sidebar else """
        @media (max-width: 768px) {
            [data-testid="stSidebar"],
            [data-testid="stExpandSidebarButton"] {
                display: none !important;
            }
        }
    """
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

        :root {
            --ink: #0F172A;
            --muted: #64748B;
            --line: rgba(148, 163, 184, 0.22);
            --surface: rgba(255, 255, 255, 0.88);
            --primary: #2563EB;
            --primary-2: #4F46E5;
            --accent: #06B6D4;
        }

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', 'Inter', system-ui, -apple-system, sans-serif;
        }

        * {
            scrollbar-width: thin;
            scrollbar-color: #94A3B8 transparent;
        }
        ::-webkit-scrollbar { width: 9px; height: 9px; }
        ::-webkit-scrollbar-thumb {
            background: linear-gradient(180deg, #94A3B8, #64748B);
            border-radius: 999px;
        }
        ::-webkit-scrollbar-track { background: transparent; }

        @keyframes bgShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        @keyframes heroShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        @keyframes fadeUp {
            from { opacity: 0; transform: translateY(8px); }
            to { opacity: 1; transform: translateY(0); }
        }

        [data-testid="stAppViewContainer"] {
            background: linear-gradient(125deg, #EEF4FF 0%, #F8FAFC 32%, #ECFBFF 68%, #F4F1FF 100%);
            background-size: 300% 300%;
            animation: bgShift 22s ease infinite;
        }

        [data-testid="stMain"] { background: transparent; }
        [data-testid="stHeader"] {
            background: rgba(248, 250, 252, 0.78);
            backdrop-filter: blur(14px);
            border-bottom: 1px solid rgba(148, 163, 184, 0.10);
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
        h2 {
            font-size: 1.45rem;
            margin-top: 1.2rem;
            padding-left: 0.7rem;
            border-left: 4px solid #3B82F6;
            line-height: 1.3;
        }
        h3 {
            font-size: 1.15rem;
            padding-left: 0.65rem;
            border-left: 3px solid #38BDF8;
            line-height: 1.35;
        }
        h4 { font-size: 1.02rem; }
        p { color: #334155; }

        /* Hero header */
        .app-hero {
            position: relative;
            overflow: hidden;
            border-radius: 26px;
            padding: 2.1rem 2.3rem;
            margin-bottom: 1.55rem;
            border: 1px solid rgba(255, 255, 255, 0.16);
            background: linear-gradient(125deg, #0B1220 0%, #13264A 36%, #1D4ED8 76%, #0891B2 100%);
            background-size: 180% 180%;
            animation: heroShift 14s ease infinite, fadeUp 0.45s ease both;
            box-shadow:
                0 24px 60px rgba(15, 23, 42, 0.22),
                inset 0 1px 0 rgba(255, 255, 255, 0.12);
            color: #fff;
        }
        .app-hero::before,
        .app-hero::after {
            content: "";
            position: absolute;
            border-radius: 50%;
            pointer-events: none;
        }
        .app-hero::before {
            width: 340px;
            height: 340px;
            right: -90px;
            top: -150px;
            background: radial-gradient(circle, rgba(34, 211, 238, 0.42), transparent 68%);
        }
        .app-hero::after {
            width: 300px;
            height: 300px;
            left: 36%;
            bottom: -190px;
            background: radial-gradient(circle, rgba(129, 140, 248, 0.36), transparent 68%);
        }
        .app-hero-badge {
            position: relative;
            z-index: 1;
            display: inline-block;
            padding: 0.34rem 0.8rem;
            border-radius: 999px;
            border: 1px solid rgba(186, 230, 253, 0.38);
            background: rgba(255, 255, 255, 0.10);
            color: #BAE6FD;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            backdrop-filter: blur(6px);
        }
        .app-hero h1 {
            position: relative;
            z-index: 1;
            color: #fff !important;
            font-size: clamp(1.75rem, 3.1vw, 2.55rem);
            line-height: 1.16;
            margin: 0.72rem 0 0.5rem;
            font-weight: 800;
            text-shadow: 0 4px 22px rgba(2, 6, 23, 0.25);
        }
        .app-hero p {
            position: relative;
            z-index: 1;
            color: #DBEAFE;
            max-width: 880px;
            margin: 0;
            font-size: 0.98rem;
            line-height: 1.72;
        }
        .hero-chips {
            position: relative;
            z-index: 1;
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-top: 1.1rem;
        }
        .hero-chip {
            padding: 0.3rem 0.68rem;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.16);
            color: #E0F2FE;
            font-size: 0.76rem;
            font-weight: 600;
            backdrop-filter: blur(5px);
        }

        /* Sidebar */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0B1220 0%, #0F1D37 52%, #102B4C 100%);
            border-right: 1px solid rgba(148, 163, 184, 0.14);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: #F8FAFC !important;
            border-left: none;
            padding-left: 0;
        }
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown {
            color: #E2E8F0;
        }
        [data-testid="stSidebarNav"] {
            background: transparent;
            padding-top: 0.65rem;
            padding-bottom: 0.5rem;
        }
        [data-testid="stSidebarNav"] a {
            border-radius: 12px;
            margin: 2px 10px;
            padding: 9px 12px;
            color: #CBD5E1 !important;
            font-weight: 500;
            transition: all 0.16s ease;
        }
        [data-testid="stSidebarNav"] a:hover {
            background: rgba(56, 189, 248, 0.13);
            color: #fff !important;
            transform: translateX(3px);
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background: linear-gradient(90deg, rgba(56, 189, 248, 0.24), rgba(99, 102, 241, 0.20));
            color: #fff !important;
            font-weight: 700;
            box-shadow:
                inset 0 0 0 1px rgba(125, 211, 252, 0.28),
                0 8px 18px rgba(2, 6, 23, 0.22);
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] [data-baseweb="input"] > div,
        [data-testid="stSidebar"] textarea,
        [data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"],
        [data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]),
        [data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
        [data-testid="stSidebar"] [data-testid="stDateInputField"] {
            background: rgba(255, 255, 255, 0.07) !important;
            border-color: rgba(148, 163, 184, 0.24) !important;
            color: #F1F5F9 !important;
            border-radius: 12px !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] span,
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] [data-testid="stSelectbox"] input[role="combobox"],
        [data-testid="stSidebar"] [data-testid="stTextInputField"],
        [data-testid="stSidebar"] [data-testid="stDateInputField"] [role="spinbutton"] {
            color: #F8FAFC !important;
            -webkit-text-fill-color: #F8FAFC !important;
            caret-color: #F8FAFC !important;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] input[role="combobox"],
        [data-testid="stSidebar"] [data-testid="stTextInputField"],
        [data-testid="stSidebar"] [data-testid="stDateInputField"] input {
            background: transparent !important;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] input[role="combobox"]::placeholder,
        [data-testid="stSidebar"] [data-testid="stTextInputField"]::placeholder,
        [data-testid="stSidebar"] [data-testid="stMultiSelect"] input::placeholder,
        [data-testid="stSidebar"] [data-testid="stDateInputField"] [data-placeholder="true"] {
            color: #94A3B8 !important;
            -webkit-text-fill-color: #94A3B8 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
        [data-testid="stSidebar"] [data-testid="stMultiSelect"] svg,
        [data-testid="stSidebar"] [data-testid="stTextInputRootElement"] svg,
        [data-testid="stSidebar"] [data-testid="stDateInputField"] svg {
            color: #CBD5E1 !important;
            fill: #CBD5E1 !important;
        }
        [data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"]:focus-within,
        [data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]):focus-within,
        [data-testid="stSidebar"] [data-testid="stTextInputRootElement"]:focus-within,
        [data-testid="stSidebar"] [data-testid="stDateInputField"]:focus-within {
            border-color: #38BDF8 !important;
        }
        [data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {
            background: linear-gradient(135deg, #2563EB, #06B6D4) !important;
            color: #fff !important;
            border-radius: 8px;
        }

        /* Buttons & page links */
        .stButton > button,
        .stButton [data-testid^="stBaseButton-"],
        .stDownloadButton > button,
        .stDownloadButton [data-testid^="stBaseButton-"],
        [data-testid="stFormSubmitButton"] > button,
        [data-testid="stFormSubmitButton"] [data-testid^="stBaseButton-"] {
            position: relative;
            overflow: hidden;
            border-radius: 12px !important;
            border: 1px solid rgba(37, 99, 235, 0.18) !important;
            background: linear-gradient(135deg, #2563EB 0%, #4F46E5 55%, #0891B2 100%) !important;
            background-size: 180% 180% !important;
            color: #fff !important;
            font-weight: 700 !important;
            letter-spacing: 0.01em;
            padding: 0.58rem 1.15rem !important;
            box-shadow: 0 10px 24px rgba(37, 99, 235, 0.26) !important;
            transition: transform 0.16s ease, box-shadow 0.16s ease, background-position 0.35s ease !important;
        }
        .stButton > button:hover,
        .stButton [data-testid^="stBaseButton-"]:hover,
        .stDownloadButton > button:hover,
        .stDownloadButton [data-testid^="stBaseButton-"]:hover,
        [data-testid="stFormSubmitButton"] > button:hover,
        [data-testid="stFormSubmitButton"] [data-testid^="stBaseButton-"]:hover {
            transform: translateY(-2px);
            background-position: 100% 50% !important;
            box-shadow: 0 15px 30px rgba(37, 99, 235, 0.34) !important;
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
            margin-top: 0.45rem;
            padding: 0.44rem 0.82rem;
            border-radius: 10px;
            background: rgba(37, 99, 235, 0.09);
            border: 1px solid rgba(37, 99, 235, 0.16);
            color: #1D4ED8 !important;
            font-size: 0.85rem;
            font-weight: 700;
            text-decoration: none !important;
            transition: all 0.16s ease;
        }
        a.stPageLink:hover {
            background: linear-gradient(135deg, #2563EB, #4F46E5);
            color: #fff !important;
            transform: translateY(-2px);
            box-shadow: 0 10px 22px rgba(37, 99, 235, 0.24);
        }

        /* Metrics */
        [data-testid="stMetric"] {
            position: relative;
            overflow: hidden;
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1.05rem 1.15rem 1rem;
            box-shadow: 0 12px 32px rgba(15, 23, 42, 0.06);
            backdrop-filter: blur(8px);
            height: 100%;
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        [data-testid="stMetric"]::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 4px;
            background: linear-gradient(90deg, #2563EB, #06B6D4, #8B5CF6);
        }
        [data-testid="stMetric"]:hover {
            transform: translateY(-3px);
            box-shadow: 0 18px 38px rgba(37, 99, 235, 0.12);
        }
        [data-testid="stMetricLabel"] {
            color: #64748B !important;
            font-weight: 700;
            font-size: 0.74rem !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
        }
        [data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-weight: 800;
            font-size: 1.7rem !important;
        }

        /* Tabs */
        [data-testid="stTabs"] [data-baseweb="tab-list"] {
            gap: 0.35rem;
            background: rgba(255, 255, 255, 0.82);
            padding: 0.36rem;
            border-radius: 15px;
            border: 1px solid var(--line);
            width: fit-content;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stTabs"] [data-baseweb="tab"] {
            border-radius: 11px;
            padding: 0.5rem 1.05rem;
            color: #64748B;
            font-weight: 700;
            background: transparent;
            transition: all 0.15s ease;
        }
        [data-testid="stTabs"] [data-baseweb="tab"]:hover { color: #1D4ED8; }
        [data-testid="stTabs"] [aria-selected="true"] {
            background: linear-gradient(135deg, #2563EB, #4F46E5) !important;
            color: #fff !important;
            box-shadow: 0 8px 18px rgba(37, 99, 235, 0.24);
        }
        [data-testid="stTabs"] [aria-selected="true"] p { color: #fff !important; }
        [data-testid="stTabs"] [data-baseweb="tab-highlight"] { display: none; }

        /* Forms, inputs, alerts, expanders */
        [data-testid="stForm"] {
            background: rgba(255, 255, 255, 0.86);
            border: 1px solid var(--line);
            border-radius: 22px;
            padding: 1.3rem 1.35rem;
            box-shadow: 0 14px 38px rgba(15, 23, 42, 0.06);
            backdrop-filter: blur(8px);
        }
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stDateInput"] input,
        [data-testid="stForm"] [data-baseweb="select"] > div,
        [data-testid="stForm"] textarea {
            border-radius: 12px !important;
        }
        [data-testid="stTextInput"] input:focus,
        [data-testid="stNumberInput"] input:focus,
        [data-testid="stForm"] textarea:focus {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14) !important;
        }
        [data-testid="stTextInput"] label,
        [data-testid="stNumberInput"] label,
        [data-testid="stSelectbox"] label,
        [data-testid="stRadio"] label,
        [data-testid="stFileUploader"] label {
            font-weight: 700;
            color: #334155;
        }
        [data-testid="stAlert"] {
            border-radius: 14px;
            border: none;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
        }
        [data-testid="stExpander"] {
            border-radius: 14px;
            border: 1px solid var(--line);
            background: rgba(255, 255, 255, 0.76);
            overflow: hidden;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.04);
        }
        [data-testid="stDataFrame"] {
            border-radius: 16px;
            overflow: hidden;
            border: 1px solid var(--line);
            box-shadow: 0 14px 36px rgba(15, 23, 42, 0.07);
        }
        [data-testid="stFileUploaderDropzone"] {
            border-radius: 16px;
            border: 1.5px dashed rgba(37, 99, 235, 0.35);
            background: rgba(239, 246, 255, 0.65);
        }

        /* Home cards */
        .section-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            margin: 0.4rem 0 0.15rem;
            color: #2563EB;
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.11em;
            text-transform: uppercase;
        }
        .section-kicker::before {
            content: "";
            width: 18px;
            height: 2px;
            border-radius: 999px;
            background: linear-gradient(90deg, #2563EB, #06B6D4);
        }
        .section-title {
            margin: 0 0 1rem;
            font-size: 1.45rem;
            font-weight: 800;
            color: var(--ink);
            letter-spacing: -0.02em;
        }
        .feature-card {
            position: relative;
            overflow: hidden;
            background: rgba(255, 255, 255, 0.90);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 1.1rem 1.15rem;
            min-height: 162px;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.05);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
        }
        .feature-card::before {
            content: "";
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            background: linear-gradient(90deg, #2563EB, #06B6D4, #8B5CF6);
            transform: scaleX(0.35);
            transform-origin: left;
            transition: transform 0.2s ease;
        }
        .feature-card:hover {
            transform: translateY(-4px);
            border-color: rgba(37, 99, 235, 0.30);
            box-shadow: 0 18px 40px rgba(37, 99, 235, 0.15);
        }
        .feature-card:hover::before { transform: scaleX(1); }
        .feature-icon {
            display: flex;
            align-items: center;
            justify-content: center;
            width: 44px;
            height: 44px;
            margin-bottom: 0.65rem;
            border-radius: 13px;
            background: linear-gradient(135deg, rgba(37, 99, 235, 0.14), rgba(6, 182, 212, 0.16));
            box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.6);
            font-size: 1.32rem;
        }
        .feature-card h4 {
            margin: 0 0 0.35rem;
            font-size: 1rem;
            color: var(--ink);
            font-weight: 800;
        }
        .feature-card p {
            margin: 0;
            color: var(--muted);
            font-size: 0.85rem;
            line-height: 1.58;
        }
        .flow-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 0.65rem;
            margin: 0.4rem 0 1.5rem;
        }
        .flow-step {
            flex: 1 1 150px;
            padding: 0.78rem 0.92rem;
            border-radius: 14px;
            background: rgba(255, 255, 255, 0.82);
            border: 1px solid var(--line);
            color: #334155;
            font-size: 0.84rem;
            font-weight: 700;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
            transition: transform 0.16s ease, box-shadow 0.16s ease;
        }
        .flow-step:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(37, 99, 235, 0.10);
        }
        .flow-step span {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 23px;
            height: 23px;
            margin-right: 0.45rem;
            border-radius: 999px;
            background: linear-gradient(135deg, #2563EB, #06B6D4);
            color: #fff;
            font-size: 0.72rem;
            font-weight: 800;
        }
        .app-footer {
            margin-top: 2.2rem;
            padding-top: 1.1rem;
            border-top: 1px solid var(--line);
            color: #94A3B8;
            font-size: 0.8rem;
            text-align: center;
        }

        /* Keep sidebar permanently open on desktop */
        @media (min-width: 769px) {
            [data-testid="stSidebarCollapseButton"],
            [data-testid="stSidebarCollapsedControl"],
            [data-testid="collapsedControl"] {
                display: none !important;
            }
        }

        /* Mobile navigation (hidden on desktop) */
        .st-key-mobile_top_nav { display: none; }

        .mobile-menu-title {
            margin: 0.15rem 0 0.35rem;
            color: #2563EB;
            font-size: 0.7rem;
            font-weight: 800;
            letter-spacing: 0.11em;
            text-transform: uppercase;
        }

        /* Tablet */
        @media (max-width: 1024px) {
            .block-container {
                padding-left: 1.35rem;
                padding-right: 1.35rem;
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.75rem !important;
            }
            [data-testid="stColumn"],
            [data-testid="column"] {
                flex: 1 1 calc(50% - 0.5rem) !important;
                width: auto !important;
                min-width: calc(50% - 0.5rem) !important;
            }
            .app-hero {
                padding: 1.7rem 1.6rem;
            }
        }

        /* Mobile */
        @media (max-width: 700px) {
            .block-container {
                padding: 3.1rem 0.85rem 2.3rem !important;
            }
            [data-testid="stHeader"] {
                background: rgba(248, 250, 252, 0.92);
            }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.65rem !important;
            }
            [data-testid="stColumn"],
            [data-testid="column"] {
                flex: 1 1 100% !important;
                width: 100% !important;
                min-width: 100% !important;
            }
            .app-hero {
                padding: 1.35rem 1.15rem;
                border-radius: 20px;
                margin-bottom: 1.05rem;
            }
            .app-hero h1 {
                font-size: 1.48rem;
                line-height: 1.22;
                margin: 0.55rem 0 0.45rem;
            }
            .app-hero p {
                font-size: 0.87rem;
                line-height: 1.62;
            }
            .app-hero-badge {
                font-size: 0.6rem;
                letter-spacing: 0.06em;
                padding: 0.28rem 0.6rem;
            }
            .hero-chips {
                gap: 0.34rem;
                margin-top: 0.8rem;
            }
            .hero-chip {
                font-size: 0.68rem;
                padding: 0.25rem 0.55rem;
            }

            [data-testid="stMetric"] {
                padding: 0.85rem 0.95rem 0.8rem;
                border-radius: 15px;
            }
            [data-testid="stMetricLabel"] {
                font-size: 0.68rem !important;
            }
            [data-testid="stMetricValue"] {
                font-size: 1.42rem !important;
            }
            [data-testid="stMetric"]:hover,
            .feature-card:hover,
            .flow-step:hover,
            a.stPageLink:hover {
                transform: none;
            }

            .section-kicker { font-size: 0.68rem; }
            .section-title {
                font-size: 1.18rem;
                margin-bottom: 0.8rem;
            }
            .flow-strip {
                flex-direction: column;
                gap: 0.5rem;
                margin-bottom: 1.15rem;
            }
            .flow-step {
                flex: 1 1 100%;
                padding: 0.68rem 0.8rem;
                font-size: 0.8rem;
            }
            .feature-card {
                min-height: 0;
                padding: 0.95rem 1rem;
                border-radius: 15px;
            }
            .feature-card::before { transform: scaleX(1); }
            .feature-icon {
                width: 38px;
                height: 38px;
                font-size: 1.12rem;
                margin-bottom: 0.55rem;
            }

            [data-testid="stTabs"] {
                overflow: hidden;
            }
            [data-testid="stTabs"] [data-baseweb="tab-list"] {
                max-width: 100%;
                overflow-x: auto;
                flex-wrap: nowrap;
                scrollbar-width: none;
            }
            [data-testid="stTabs"] [data-baseweb="tab-list"]::-webkit-scrollbar {
                display: none;
            }
            [data-testid="stTabs"] [data-baseweb="tab"] {
                flex: 0 0 auto;
                white-space: nowrap;
                padding: 0.45rem 0.78rem;
                font-size: 0.84rem;
            }

            .stButton > button,
            .stButton [data-testid^="stBaseButton-"],
            .stDownloadButton > button,
            .stDownloadButton [data-testid^="stBaseButton-"],
            [data-testid="stFormSubmitButton"] > button,
            [data-testid="stFormSubmitButton"] [data-testid^="stBaseButton-"] {
                width: 100%;
                min-height: 44px;
                padding: 0.62rem 0.9rem !important;
            }
            a.stPageLink {
                width: 100%;
                justify-content: center;
                min-height: 40px;
                padding: 0.5rem 0.8rem;
            }

            input, textarea, select {
                font-size: 16px !important;
            }
            [data-testid="stForm"] {
                padding: 1rem 0.9rem;
                border-radius: 18px;
            }
            [data-testid="stDataFrame"] {
                overflow-x: auto;
                border-radius: 12px;
            }
            [data-testid="stFileUploaderDropzone"] {
                padding: 0.9rem;
            }

            h2 {
                font-size: 1.2rem;
                padding-left: 0.55rem;
                border-left-width: 3px;
            }
            h3 {
                font-size: 1.05rem;
                padding-left: 0.52rem;
            }
            p { font-size: 0.9rem; }

            [data-testid="stSidebar"] {
                width: min(88vw, 340px) !important;
            }
            [data-testid="stSidebarNav"] a {
                padding: 11px 12px;
            }
            [data-testid="stSidebar"] input,
            [data-testid="stSidebar"] textarea {
                font-size: 16px !important;
            }
            .app-footer {
                margin-top: 1.6rem;
                font-size: 0.74rem;
                line-height: 1.6;
            }
        }

        /* Mobile bottom navigation & responsive menu (<= 768px) */
        @media (max-width: 768px) {
            [data-testid="stStatusWidget"],
            [data-testid="stAppDeployButton"],
            [data-testid="stToolbarActions"] {
                display: none !important;
            }
            [data-testid="stSidebarNav"] {
                display: none !important;
            }
            .st-key-mobile_top_nav {
                display: block !important;
                position: fixed;
                top: 0.5rem;
                left: 0.65rem;
                width: 42px !important;
                max-width: 42px !important;
                z-index: 999999;
            }
            .st-key-mobile_top_nav > div,
            .st-key-mobile_top_nav [data-testid="stPopover"],
            .st-key-mobile_top_nav [data-testid="stPopover"] > div {
                width: 42px !important;
                max-width: 42px !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"] {
                display: flex !important;
                align-items: center !important;
                justify-content: center !important;
                width: 42px !important;
                height: 42px !important;
                min-height: 42px;
                padding: 0 !important;
                border: 1px solid rgba(148, 163, 184, 0.25) !important;
                border-radius: 12px !important;
                background: rgba(255, 255, 255, 0.92) !important;
                box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12) !important;
                color: #0F172A !important;
                -webkit-backdrop-filter: blur(10px);
                backdrop-filter: blur(10px);
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"]:hover {
                background: rgba(37, 99, 235, 0.10) !important;
                color: #1D4ED8 !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"] > div {
                flex-direction: row !important;
                align-items: center !important;
                justify-content: center !important;
                gap: 0 !important;
                margin-right: 0 !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"] [data-testid="stMarkdownContainer"] {
                display: none !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"] > div > div[aria-hidden="true"] {
                display: none !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"] [data-testid="stIconMaterial"] {
                font-size: 1.5rem !important;
                width: 1.5rem !important;
                height: 1.5rem !important;
                color: #0F172A !important;
            }
            .st-key-mobile_top_nav [data-testid="stPopoverButton"]:hover [data-testid="stIconMaterial"] {
                color: #1D4ED8 !important;
            }
            [data-testid="stSidebar"] {
            [data-testid="stSidebarContent"] {
                padding-left: 0.95rem !important;
                padding-right: 0.95rem !important;
                padding-bottom: 1.6rem !important;
            }
            [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
                gap: 0.7rem !important;
            }
            [data-testid="stSidebar"] h1,
            [data-testid="stSidebar"] h2,
            [data-testid="stSidebar"] h3 {
                font-size: 1.08rem !important;
                font-weight: 800 !important;
                margin: 0.15rem 0 0.35rem !important;
                padding-bottom: 0.55rem !important;
                border-bottom: 1px solid rgba(148, 163, 184, 0.22) !important;
                letter-spacing: -0.01em;
            }
            [data-testid="stSidebar"] label,
            [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
                color: #CBD5E1 !important;
                font-size: 0.8rem !important;
                font-weight: 600 !important;
                margin-bottom: 0.1rem !important;
            }
            [data-testid="stSidebar"] [data-testid="stTextInputRootElement"],
            [data-testid="stSidebar"] [data-testid="stTextInput"] input,
            [data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"],
            [data-testid="stSidebar"] [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]),
            [data-testid="stSidebar"] [data-testid="stDateInputField"],
            [data-testid="stSidebar"] textarea {
                background: rgba(255, 255, 255, 0.08) !important;
                color: #F8FAFC !important;
                border: 1px solid rgba(148, 163, 184, 0.30) !important;
                border-radius: 12px !important;
                min-height: 42px;
            }
            [data-testid="stSidebar"] [data-testid="stTextInput"] input,
            [data-testid="stSidebar"] [data-testid="stDateInput"] input {
                border: none !important;
                background: transparent !important;
                min-height: unset;
                color: #F8FAFC !important;
            }
            [data-testid="stSidebar"] [data-testid="stTextInputField"] {
                padding: 0 0.75rem !important;
            }
            [data-testid="stSidebar"] [data-testid="stTextInput"] input::placeholder,
            [data-testid="stSidebar"] [data-testid="stDateInput"] input::placeholder {
                color: #94A3B8 !important;
                opacity: 1 !important;
            }
            [data-testid="stSidebar"] [data-testid="stDateInput"] > div,
            [data-testid="stSidebar"] [data-baseweb="base-input"],
            [data-testid="stSidebar"] [data-baseweb="input"] {
                background: rgba(255, 255, 255, 0.08) !important;
                border: 1px solid rgba(148, 163, 184, 0.30) !important;
                border-radius: 12px !important;
            }
            [data-testid="stSidebar"] [data-baseweb="input"] input {
                border: none !important;
                background: transparent !important;
            }
            [data-testid="stSidebar"] [data-testid="stDateInput"] svg {
                color: #CBD5E1 !important;
                fill: #CBD5E1 !important;
            }
            [data-testid="stSidebar"] [data-testid="stMultiSelect"] > div > div,
            [data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div,
            [data-testid="stSidebar"] [data-baseweb="select"] > div {
                background: rgba(255, 255, 255, 0.08) !important;
                border: 1px solid rgba(148, 163, 184, 0.30) !important;
                border-radius: 12px !important;
                color: #F8FAFC !important;
                min-height: 42px;
            }
            [data-testid="stSidebar"] [data-baseweb="select"] span,
            [data-testid="stSidebar"] [data-baseweb="select"] input {
                color: #F8FAFC !important;
            }
            [data-testid="stSidebar"] [data-baseweb="select"] svg {
                color: #CBD5E1 !important;
                fill: #CBD5E1 !important;
            }
            [data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {
                border-radius: 8px !important;
                padding: 3px 6px !important;
                font-size: 0.75rem !important;
                line-height: 1.15 !important;
            }
            [data-testid="stSidebar"] [data-baseweb="tag"] span {
                color: #fff !important;
            }
            [data-testid="stPopoverBody"] {
                border-radius: 18px !important;
                border: 1px solid var(--line) !important;
                box-shadow: 0 18px 42px rgba(15, 23, 42, 0.20) !important;
                padding: 0.65rem !important;
            }
            [data-testid="stPopoverBody"] a[data-testid="stPageLink-NavLink"] {
                border-radius: 12px !important;
                padding: 10px 12px !important;
                color: #334155 !important;
                font-weight: 600;
            }
            [data-testid="stPopoverBody"] a[data-testid="stPageLink-NavLink"]:hover {
                background: rgba(37, 99, 235, 0.08) !important;
                color: #1D4ED8 !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(f"<style>{sidebar_css}</style>", unsafe_allow_html=True)
    force_desktop_sidebar()
    mobile_nav()


def force_desktop_sidebar() -> None:
    components.html(
        """
        <script>
        (function () {
            try {
                const parentWin = window.parent;
                const doc = parentWin.document;
                const isDesktop = () => parentWin.innerWidth > 768;
                let lastClick = 0;
                function expandSidebar() {
                    if (!isDesktop()) return;
                    if (Date.now() - lastClick < 500) return;
                    const btn = doc.querySelector(
                        '[data-testid="stExpandSidebarButton"], ' +
                        '[data-testid="stSidebarCollapsedControl"], ' +
                        '[data-testid="collapsedControl"]'
                    );
                    if (!btn) return;
                    const style = parentWin.getComputedStyle(btn);
                    if (style.display === 'none' || style.visibility === 'hidden') return;
                    lastClick = Date.now();
                    btn.click();
                }
                const observer = new MutationObserver(expandSidebar);
                observer.observe(doc.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-expanded', 'style', 'class'] });
                parentWin.addEventListener('resize', expandSidebar);
                expandSidebar();
                setTimeout(expandSidebar, 250);
                setTimeout(expandSidebar, 800);
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
    )


def mobile_nav() -> None:
    with st.container(key="mobile_top_nav"):
        with st.popover(
            "Menu",
            icon=":material/menu:",
            width=270,
            key="mobile_nav_menu",
        ):
            st.markdown(
                '<div class="mobile-menu-title">Navigasi</div>',
                unsafe_allow_html=True,
            )
            for path, label, icon in MOBILE_NAV_ALL:
                try:
                    st.page_link(path, label=label, icon=icon, width="stretch")
                except Exception:
                    pass


def page_header(
    title: str,
    subtitle: str = "",
    badge: str = "",
    chips: list[str] | None = None,
) -> None:
    badge_html = (
        f'<div class="app-hero-badge">{html.escape(badge)}</div>' if badge else ""
    )
    subtitle_html = (
        f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    )
    chips_html = ""
    if chips:
        chips_html = (
            '<div class="hero-chips">'
            + "".join(f'<span class="hero-chip">{html.escape(chip)}</span>' for chip in chips)
            + "</div>"
        )
    st.markdown(
        f"""
        <div class="app-hero">
            {badge_html}
            <h1>{html.escape(title)}</h1>
            {subtitle_html}
            {chips_html}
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
