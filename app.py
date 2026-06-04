import streamlit as st
from engine import ContextEvaluatorEngine

st.set_page_config(page_title="Context-Driven Supplier Evaluator", layout="wide")

if "engine" not in st.session_state:
    st.session_state.engine = ContextEvaluatorEngine()

if "evaluations" not in st.session_state:
    st.session_state.evaluations = None
    st.session_state.memo = None

st.markdown(
    """
    <div style='text-align: center; margin-bottom: 30px;'>
        <h1>Context-Driven Supplier Evaluator</h1>
        <p style='color: gray;'>AI Procurement Decision Engine based on your specific Business Vision</p>
    </div>
    """,
    unsafe_allow_html=True
)

tab1, tab2, tab3 = st.tabs(["Step 1: Document Upload", "Step 2: AI Evaluations", "Step 3: Final Memo"])

with tab1:
    st.markdown("### 1. Your Company Context")
    st.write("Upload a PDF describing your business goals, current stage, and specific procurement requirements.")
    company_files = st.file_uploader("Upload Company Requirements (Optional, PDFs)", type=["pdf"], accept_multiple_files=True)
    
    st.markdown("### 2. Supplier Proposals")
    st.write("Upload the proposals received from suppliers.")
    supplier_files = st.file_uploader("Upload Supplier Proposals (PDFs)", type=["pdf"], accept_multiple_files=True)
    
    if st.button("Evaluate Suppliers", type="primary", disabled=(not supplier_files)):
        with st.spinner("Extracting text from all PDFs..."):
            
            # handle optional multiple files
            company_text = ""
            if company_files:
                for cf in company_files:
                    company_text += f"--- Document: {cf.name} ---\n"
                    company_text += st.session_state.engine.extract_text_from_pdf(cf) + "\n\n"
            else:
                company_text = "No specific company context provided. Evaluate based on standard enterprise procurement best practices (e.g., lowest price, fastest delivery, best warranty)."
                
            supplier_texts = []
            for f in supplier_files:
                text = st.session_state.engine.extract_text_from_pdf(f)
                supplier_texts.append({"filename": f.name, "text": text})
                
        evaluations = []
        for s in supplier_texts:
            with st.spinner(f"Evaluating {s['filename']} against company context..."):
                eval_data = st.session_state.engine.evaluate_supplier(company_text, s['text'])
                eval_data["source_file"] = s['filename']
                evaluations.append(eval_data)
                
        st.session_state.evaluations = sorted(evaluations, key=lambda x: x.get("suitability_score", 0), reverse=True)
        
        with st.spinner("Writing Executive Recommendation Memo..."):
            st.session_state.memo = st.session_state.engine.generate_final_memo(st.session_state.evaluations)
            
        st.success("Evaluation Complete! Check Tabs 2 and 3.")

with tab2:
    st.markdown("### Supplier Suitability Scores")
    st.write("The AI evaluated each supplier individually against your uploaded Company Context.")
    
    if st.session_state.evaluations:
        for ev in st.session_state.evaluations:
            score = ev.get("suitability_score", 0)
            color = "green" if score >= 80 else "orange" if score >= 60 else "red"
            
            with st.expander(f"{ev.get('supplier_name', 'Unknown')} - Score: {score}/100", expanded=(score >= 80)):
                st.markdown(f"**Score:** <span style='color:{color}; font-weight:bold; font-size:1.2rem;'>{score}/100</span>", unsafe_allow_html=True)
                st.write(f"**Alignment with our Vision:** {ev.get('alignment_with_vision')}")
                
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Pros (Based on Requirements)**")
                    for p in ev.get("pros", []):
                        st.write(f"- {p}")
                with c2:
                    st.markdown("**Cons (Based on Requirements)**")
                    for c in ev.get("cons", []):
                        st.write(f"- {c}")
                
                st.caption(f"Source file: {ev.get('source_file')}")
    else:
        st.info("Upload documents in Step 1 to see evaluations.")
with tab3:
    st.markdown("### Executive Recommendation")
    
    if st.session_state.memo:
        st.markdown(st.session_state.memo)
    else:
        st.info("Upload documents in Step 1 to generate the final memo.")
