import os
import json
import re
from typing import Dict, Any, List
from pypdf import PdfReader
from io import BytesIO
from dotenv import load_dotenv
from langchain_community.chat_models import ChatOCIGenAI

load_dotenv()

EVALUATION_PROMPT = """You are an expert Procurement Analyst and Strategic Advisor.
Evaluate the following Supplier Proposal against our specific Company Requirements and Business Context.

COMPANY CONTEXT & REQUIREMENTS:
--------------------------------------------------
{company_context}
--------------------------------------------------

SUPPLIER PROPOSAL TO EVALUATE:
--------------------------------------------------
{supplier_proposal}
--------------------------------------------------

You MUST return your response as a valid JSON object matching this exact schema:
{{
  "supplier_name": "Name of the supplier",
  "suitability_score": integer (1 to 100, where 100 is a perfect fit for our context),
  "alignment_with_vision": "1-2 sentences explaining how this offer aligns or clashes with our current business stage/vision.",
  "pros": ["pro 1 based on our requirements", "pro 2"],
  "cons": ["con 1 based on our requirements", "con 2"]
}}

Return ONLY the JSON object. Do not include markdown formatting or conversational text outside the JSON.
"""

reviewer_prompt = """You are the VP of Procurement.
Review the following individual supplier evaluations that were scored against our company requirements.

Supplier Evaluations:
--------------------------------------------------
{evaluations}
--------------------------------------------------

Write a final Executive Recommendation Memo in professional Markdown.
1. Declare the winning supplier based on the highest suitability score.
2. Explain WHY they won specifically in the context of our business vision and requirements.
3. Detail the critical trade-offs or risks associated with the chosen supplier.
4. Briefly summarize why the other suppliers were rejected.
"""

class ContextEvaluatorEngine:
    def __init__(self):
        self.compartment_id = os.getenv("OCI_COMPARTMENT_ID")
        self.service_endpoint = os.getenv("OCI_SERVICE_ENDPOINT")
        self.profile = os.getenv("OCI_CONFIG_PROFILE", "DEFAULT")
        self.llm = None
        self._initialize_model()

    def _initialize_model(self):
        try:
            self.llm = ChatOCIGenAI(
                model_id=os.getenv("OCI_COHERE_MODEL_ID", "cohere.command-a-03-2025"),
                service_endpoint=self.service_endpoint,
                compartment_id=self.compartment_id,
                auth_type="API_KEY",
                auth_profile=self.profile,
                model_kwargs={"temperature": 0.1, "max_tokens": 1500},
                provider="cohere"
            )
        except Exception as e:
            print(f"Failed to initialize OCI model: {e}")

    def extract_text_from_pdf(self, pdf_file) -> str:
        """extracts text from an uploaded Streamlit PDF file (BytesIO) or file path."""
        try:
            reader = PdfReader(pdf_file)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            return f"Error extracting PDF: {str(e)}"

    def evaluate_supplier(self, company_context: str, supplier_proposal: str) -> Dict[str, Any]:
        """evaluates a single supplier against the company context using OCI GenAI."""
        if not self.llm:
            raise Exception("AI Engine not initialized.")

        prompt = EVALUATION_PROMPT.format(
            company_context=company_context, 
            supplier_proposal=supplier_proposal
        )
        
        response = self.llm.invoke(prompt)
        clean = re.sub(r"```json|```", "", response.content).strip()
        
        try:
            return json.loads(clean)
        except json.JSONDecodeError:
            return {
                "supplier_name": "Error Parsing JSON",
                "suitability_score": 0,
                "alignment_with_vision": "Failed to parse AI response.",
                "pros": [],
                "cons": []
            }

    def generate_final_memo(self, evaluations: List[Dict[str, Any]]) -> str:
        """write the final recommendation memo based on all evaluations."""
        if not self.llm:
            return "Error: AI Engine not initialized."

        evals_str = json.dumps(evaluations, indent=2)
        prompt = reviewer_prompt.format(evaluations=evals_str)
        response = self.llm.invoke(prompt)
        return response.content
