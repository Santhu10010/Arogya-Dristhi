# Arogya Dristhi

An educational health-awareness prototype with separate cardiovascular, diabetes, and lifestyle modules.

## Project description

Arogya Dristhi is a small, explainable health-risk assessment prototype. It has three independent modules for cardiovascular, diabetes, and lifestyle domains. Users can enter supported health values manually or review and confirm values extracted from supported diagnostic reports. The app presents model outputs with explanations of influential inputs and the model's data and evaluation limitations.

**Important:** This is a health-awareness learning tool for everyday people. It is not a diagnostic device, does not provide treatment advice, and must not imply that an association shown by a model is causal.

## Quick start

### Prerequisites

- Python 3.11 or newer
- pip (Python package installer)

### Installation

1. Clone or download this repository:
   ```bash
   git clone <repository-url>
   cd healthintel-ai
   ```

2. Create and activate a virtual environment (recommended):
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the app

```bash
streamlit run app.py
```

The app will open in your default browser at http://127.0.0.1:8501.

## Project structure

```
healthintel-ai/
├── app.py                 # Streamlit entry point
├── pages/                 # Streamlit multi-page UI
├── config/                # Configuration and UI tokens
├── src/healthintel/       # Core application modules
├── model_cards/           # Model documentation
├── artifacts/             # Model artifacts (local only)
├── data/                  # Training datasets (local only)
└── training/              # Offline training scripts
```

## Key features

- **Separate modules:** Cardiovascular, diabetes, and lifestyle domains are independent
- **Manual input:** Clear forms with validation, units, and allowed ranges
- **Report upload:** Supported structured report parsing with user confirmation
- **Explainable outputs:** SHAP-based feature explanations describing model behavior
- **Transparent limitations:** Model documentation, dataset provenance, and evaluation results
- **Educational focus:** Plain-language, non-diagnostic health awareness and evidence gates

## Privacy and data handling

- User-entered health values and uploaded reports remain in session memory by default
- No persistent storage of personal health information in the MVP
- No transmission of health data to external services in the MVP
- Model artifacts and training data are kept locally

## Development

### Documentation priority order

When documents conflict, use this priority:

1. `PRD.md` - Product Requirements Document
2. `DESIGN.md` - UI Design System  
3. `ARCHITECTURE.md` - Technical Architecture
4. `DATABASE.md` - Database Design (for future)
5. `API.md` - API Contract (for future)
6. `PLAN.md` - Implementation Roadmap

### Environment variables

Copy `.env.example` to `.env` and modify as needed:
```bash
cp .env.example .env
```

### Running with custom settings

```bash
export HEALTHINTEL_ENV=local
export HEALTHINTEL_LOG_LEVEL=DEBUG
streamlit run app.py
```

## License and acknowledgments

This project uses educational datasets under their respective licenses. See each dataset's provenance documentation in the model cards.

The prototype synthesizes literature findings from 15 supplied research papers but does not represent a complete systematic review.

## Contact

For academic review or research collaboration inquiries, please see the project documentation.

---

**Health-awareness learning tool — not a diagnosis**
