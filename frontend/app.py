
import streamlit as st
import requests
from pathlib import Path
import base64

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PDF_ROOT = PROJECT_ROOT / "collection" / "raw"


def resolve_source_pdf(source_path):
    if not source_path:
        return None

    normalized = str(source_path).replace("\\", "/")

    if normalized.startswith("collection/raw/"):
        normalized = normalized[len("collection/raw/"):]

    pdf_path = (PDF_ROOT / normalized).resolve()

    if not pdf_path.is_relative_to(PDF_ROOT.resolve()):
        return None

    if pdf_path.is_file() and pdf_path.suffix.lower() == ".pdf":
        return pdf_path

    return None


API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="TERRAIN | RemoteGIS",
    page_icon="🛰️",
    layout="wide",
    initial_sidebar_state="expanded",
)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
BACKGROUND_FILE = ASSETS_DIR / "img.jpg"


def get_background_css():
    if BACKGROUND_FILE.exists():
        encoded = base64.b64encode(
            BACKGROUND_FILE.read_bytes()
        ).decode()

        return f"""
        background-image:
            linear-gradient(
                rgba(10, 20, 17, 0.88),
                rgba(10, 20, 17, 0.94)
            ),
            url("data:image/jpeg;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-attachment: fixed;
        """

    return "background: #0c1714;"


# ------------------------------------
# CUSTOM THEME
# ------------------------------------

st.markdown(
    f"""
    <style>

    .stApp {{
        {get_background_css()}
        color: #e9f0e8;
    }}

    /* Restrict main workspace width */
    .block-container {{
        max-width: 850px !important;
        padding-top: 2.8rem !important;
        padding-bottom: 4rem !important;
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background: rgba(15, 29, 24, 0.96);
        border-right: 1px solid rgba(177, 211, 175, 0.12);
    }}

    [data-testid="stSidebar"] .block-container {{
        padding-top: 2rem !important;
    }}

    /* Typography */
    h1, h2, h3 {{
        color: #f0f4ec !important;
        letter-spacing: -0.035em;
    }}

    h1 {{
        font-size: 3.3rem !important;
        font-weight: 650 !important;
    }}

    p {{
        line-height: 1.7;
    }}

    /* Inputs */
    .stTextArea textarea {{
        background: rgba(24, 42, 34, 0.94) !important;
        border: 1px solid rgba(178, 213, 174, 0.24) !important;
        border-radius: 12px !important;
        color: #f0f4ec !important;
        font-size: 1rem !important;
    }}

    .stTextArea textarea:focus {{
        border-color: #a8cf9b !important;
        box-shadow: 0 0 0 1px #a8cf9b !important;
    }}

    /* Primary button */
    button[kind="primary"] {{
        background: #b9d6a8 !important;
        color: #14251b !important;
        border: none !important;
        border-radius: 9px !important;
        font-weight: 650 !important;
        min-height: 45px !important;
    }}

    button[kind="primary"]:hover {{
        background: #d0e5c4 !important;
    }}

    /* Secondary buttons */
    button[kind="secondary"] {{
        border: 1px solid rgba(184, 211, 180, 0.24);
        background: rgba(27, 47, 38, 0.78);
        color: #dbe9d7;
        border-radius: 9px;
    }}

    /* Result containers */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: rgba(18, 35, 28, 0.84);
        border-color: rgba(176, 212, 170, 0.16);
        border-radius: 14px;
    }}

    /* Dividers */
    hr {{
        border-color: rgba(180, 210, 175, 0.16) !important;
    }}

    /* Small labels */
    .eyebrow {{
        color: #a9c79f;
        font-size: 0.72rem;
        letter-spacing: 0.17em;
        font-weight: 700;
        text-transform: uppercase;
    }}

    .brand {{
        font-size: 1.7rem;
        font-weight: 750;
        letter-spacing: 0.09em;
        color: #f0f4ec;
    }}

    .muted {{
        color: #9caf9f;
        font-size: 0.86rem;
    }}

    .hero-description {{
        color: #b8cabb;
        font-size: 1.02rem;
        max-width: 620px;
        line-height: 1.8;
    }}

    </style>
    """,
    unsafe_allow_html=True,
)



with st.sidebar:

    st.markdown(
        '<div class="brand">◈ TERRAIN</div>',
        unsafe_allow_html=True,
    )

    st.caption("REMOTE GIS INTELLIGENCE")

    st.divider()

    st.markdown(
        '<div class="eyebrow">Research filters</div>',
        unsafe_allow_html=True,
    )

    theme = st.selectbox(
        "Data theme",
        ["All", "LULC", "Wasteland", "Degradation"],
    )

    state = st.selectbox(
        "Geographic region",
        [
            "All",
            "Goa",
            "Gujarat",
            "Himachal Pradesh",
            "Tamil Nadu",
        ],
    )

    year = st.selectbox(
        "Observation period",
        [
            "All",
            "2005-2006",
            "2011-2012",
            "2015-2016",
            "2008",
        ],
    )

    st.caption(
        "Filters refine document retrieval. "
        "SQL comparisons use the locations, categories "
        "and years specified in your question."
    )

    st.divider()



if "question" not in st.session_state:
    st.session_state.question = ""

if "result" not in st.session_state:
    st.session_state.result = None

if "last_question" not in st.session_state:
    st.session_state.last_question = ""


# ------------------------------------
# MAIN HEADER
# ------------------------------------

st.markdown(
    '<div class="eyebrow">Satellite-derived land intelligence</div>',
    unsafe_allow_html=True,
)

st.title("Read the landscape.")

st.markdown(
    """
    <div class="hero-description">
        Explore how India's land is changing through
        satellite-derived reports, structured measurements
        and evidence-backed geospatial analysis.
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")

st.markdown(
    '<div class="eyebrow">01 / Research query</div>',
    unsafe_allow_html=True,
)

question = st.text_area(
    "Your question",
    key="question",
    label_visibility="collapsed",
    placeholder=(
        "How much did urban built-up land increase "
        "in Gujarat between 2005 and 2015?"
    ),
    height=115,
)

analyze = st.button(
    "Analyze landscape  ↗",
    type="primary",
    use_container_width=True,
)


# API REQUEST

if analyze:

    if not question.strip():
        st.warning("Enter a question to begin the analysis.")

    else:

        payload = {
            "question": question.strip(),
            "theme": None if theme == "All" else theme,
            "state": None if state == "All" else state,
            "year": None if year == "All" else year,
        }

        with st.spinner("Examining geographic evidence..."):

            try:
                response = requests.post(
                    f"{API_URL}/ask",
                    json=payload,
                    timeout=120,
                )

                response.raise_for_status()

                st.session_state.result = response.json()
                st.session_state.last_question = question.strip()

            except requests.exceptions.RequestException as exc:
                st.error(
                    "Analysis could not be completed. "
                    "Check the FastAPI server or Groq rate limits."
                )
                st.caption(str(exc))


# ANALYSIS RESULTS

if st.session_state.result is not None:

    result = st.session_state.result

    st.divider()

    st.markdown(
        '<div class="eyebrow">02 / Analysis findings</div>',
        unsafe_allow_html=True,
    )

    st.subheader("Research findings")

    st.caption(st.session_state.last_question)

    method = result.get("method", "unknown")

    method_labels = {
        "sql": "STATE DATA / SQL",
        "district_sql": "DISTRICT DATA / SQL",
        "document_rag": "DOCUMENT EVIDENCE / HYBRID RAG",
    }

    with st.container(border=True):

        st.caption(
            method_labels.get(method, method.upper())
        )

        st.markdown(
            result.get("answer", "No answer returned.")
        )

    warnings = result.get("warnings", [])

    for warning in warnings:
        message = (
            warning.get("warning", "Unknown data-quality issue")
            if isinstance(warning, dict)
            else str(warning)
        )

        if "numerical measurements that have not been independently verified" in message.lower():
            continue

        st.warning(message)

# ------------------------------------
# SOURCE DOCUMENTS
# ------------------------------------
if st.session_state.result is not None:

    result = st.session_state.result

    sources = result.get("sources", [])

    if sources:
        st.markdown(
            '<div class="eyebrow">03 / Source records</div>',
            unsafe_allow_html=True,
        )

        with st.expander(
            f"View source documents ({len(sources)})",
            expanded=False,
        ):
            for index, source in enumerate(sources, 1):

                source_path = source.get("source_pdf", "")
                page = source.get("page")

                filename = Path(
                    str(source_path).replace("\\", "/")
                ).name

                pdf_path = resolve_source_pdf(source_path)

                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"**{index:02d} · {filename}**")
                    st.caption(source_path)

                    if page is not None:
                        st.caption(f"Page {page}")

                with col2:
                    if pdf_path:
                        st.download_button(
                            label="↓ PDF",
                            data=pdf_path.read_bytes(),
                            file_name=(
                                f"{pdf_path.parent.parent.name}_"
                                f"{pdf_path.parent.name}_"
                                f"{pdf_path.name}"
                            ),
                            mime="application/pdf",
                            key=f"download_{index}",
                            use_container_width=True,
                        )
                    else:
                        st.caption("PDF unavailable")

                if index < len(sources):
                    st.divider()

st.divider()

