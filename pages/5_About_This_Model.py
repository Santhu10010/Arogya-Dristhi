"""
About This Model Page.

Evaluator-facing model information page following DESIGN.md section 5.9.
"""
import streamlit as st
import pandas as pd

from src.healthintel.ui.components import card, badge, alert
from src.healthintel.ui.theme import theme
from src.healthintel.ui.global_importance import render_global_feature_importance
from src.healthintel.services.model_registry import registry
from config.settings import settings


def main():
    """Render the model information page."""
    from src.healthintel.services.auth_service import require_authentication
    require_authentication()

    # Get all modules from registry
    if not registry:
        st.error("Model registry not available. Please check configuration.")
        return

    all_modules = registry.get_all_modules()

    # Native Streamlit headings prevent indented HTML from being interpreted
    # as a Markdown code block and keep the page accessible.
    st.caption("TECHNICAL DETAILS · OPTIONAL READING")
    st.title("How these checks were developed", icon=":material/analytics:")
    st.write(
        "Review each independent model's target, cohort, inputs, evaluation, and limitations. "
        "Reported results belong to their documented datasets and evaluation protocols."
    )
    st.subheader("Select a model domain")

    # Create tabs for each module
    tab_names = [module.display_name for module in all_modules]
    tabs = st.tabs(tab_names)

    for i, (tab, module) in enumerate(zip(tabs, all_modules)):
        with tab:
            render_module_details(module)


def render_module_details(module):
    """Render detailed model information for a specific module."""
    # Module header and status use native elements for consistent rendering.
    st.header(module.display_name)
    st.markdown(badge(
        "Sleep Habits Learning Module — In Progress" if module.domain_key == "lifestyle" else "Diabetes Patterns Learning Module — In Review" if module.domain_key == "diabetes" and not module.is_available else "Available for health-awareness learning" if module.is_available else "Temporarily unavailable",
        variant="success" if module.is_available and module.domain_key != "lifestyle" else "warning",
    ), unsafe_allow_html=True)

    # Show availability status
    if module.is_available:
        if module.domain_key == "lifestyle":
            alert(
                title="Personal sleep estimates are not available",
                message="This learning module remains in progress because its current evidence is not strong enough for a responsible personal estimate.",
                variant="warning",
            )
        else:
            alert(
                title="Use this information carefully",
                message="This check is for health-awareness learning. It cannot diagnose, rule out, or confirm a health condition.",
                variant="success",
            )
    else:
        availability_reason = (
            "The sleep-habits learning module is still in progress" if module.domain_key == "lifestyle"
            else "The diabetes-patterns learning module is in review and intentionally has no personal-score workflow" if module.domain_key == "diabetes"
            else "This check is temporarily unavailable"
        )
        alert(
            title="This check is unavailable",
            message=f"This module is not available for predictions. {availability_reason}",
            variant="warning",
        )

    # Evidence checklist completion
    completion = module.get_checklist_completion()
    st.subheader(f"Evidence checklist: {completion:.1f}% complete")

    # Render all sections (DESIGN.md section 5.9 order)
    sections = [
        {
            "title": "Intended Use and Target",
            "content": render_intended_use_section(module),
            "status": "target_defined" in module.evidence_checklist,
        },
        {
            "title": "Eligible Population",
            "content": render_eligible_population_section(module),
            "status": "dataset_provenance_documented" in module.evidence_checklist,
        },
        {
            "title": "Dataset Provenance and Cohort",
            "content": render_dataset_provenance_section(module),
            "status": "dataset_provenance_documented" in module.evidence_checklist,
        },
        {
            "title": "Features and Preprocessing",
            "content": render_features_section(module),
            "status": "feature_schema_frozen" in module.evidence_checklist,
        },
        {
            "title": "Train/Validation/Test Design",
            "content": render_split_design_section(module),
            "status": "split_protocol_documented" in module.evidence_checklist,
        },
        {
            "title": "Selected Model and Threshold",
            "content": render_model_section(module),
            "status": "model_trained_and_evaluated" in module.evidence_checklist,
        },
        {
            "title": "Performance Graph",
            "content": lambda: render_performance_graph(module),
            "status": bool(module.manifest.get("evaluations")),
        },
        {
            "title": "Measured Metrics",
            "content": render_metrics_section(module),
            "status": "metrics_reported" in module.evidence_checklist,
        },
        {
            "title": "Calibration and Uncertainty",
            "content": render_calibration_section(module),
            "status": "calibration_assessed" in module.evidence_checklist,
        },
        {
            "title": "Explanation Method",
            "content": render_explanation_section(module),
            "status": True,  # Always show explanation method framework
        },
        {
            "title": "Subgroup Evidence",
            "content": render_subgroup_section(module),
            "status": False,  # Not in checklist yet
        },
        {
            "title": "Global Feature Importance",
            "content": render_global_feature_importance_section(module),
            "status": module.is_available,
        },
        {
            "title": "Limitations",
            "content": render_limitations_section(module),
            "status": "limitations_documented" in module.evidence_checklist,
        },
        {
            "title": "Reproduction Information",
            "content": render_reproduction_section(module),
            "status": module.model_version is not None,
        },
    ]

    # Match the reference documentation layout: a wide evidence column with a
    # narrower analysis rail. Keep the section contents and evidence unchanged.
    analysis_titles = {
        "Performance Graph",
        "Calibration and Uncertainty",
        "Explanation Method",
        "Subgroup Evidence",
        "Global Feature Importance",
        "Limitations",
        "Reproduction Information",
    }
    evidence_column, analysis_column = st.columns([1.55, 1], vertical_alignment="top")
    for column, selected_sections in (
        (evidence_column, [item for item in sections if item["title"] not in analysis_titles]),
        (analysis_column, [item for item in sections if item["title"] in analysis_titles]),
    ):
        with column:
            for section in selected_sections:
                card(
                    title=section["title"],
                    content=section["content"],
                    status="success" if section.get("status") else "warning",
                    margin_bottom=theme.get_spacing(4),
                )


def render_intended_use_section(module):
    """Render intended use and target section."""
    target = module.target
    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Target
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {target.get('name', '<em>Target definition in progress</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Target Definition
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {target.get('definition', '<em>Definition in progress</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Positive Class Meaning
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {target.get('positive_class', '<em>Positive class definition in progress</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Intended Use
        </h4>
        <p style="margin: 0;">
            {target.get('intended_use', 'Educational/research estimate; not a diagnosis.')}
        </p>
    </div>
    """


def render_eligible_population_section(module):
    """Render eligible population section."""
    target = module.target
    population = target.get('eligible_population', 'Population definition in progress')

    if module.domain_key == "diabetes":
        population_notes = target.get('population_notes', '')
        notes_html = f"""
        <p style="font-size: {theme.typography['small']['size']};
                  color: {theme.colors['warning']};
                  margin: {theme.get_spacing(2)} 0 {theme.get_spacing(3)} 0;">
            {population_notes}
        </p>
        """ if population_notes else ""
    else:
        notes_html = ""

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {population}
        </p>
        {notes_html}
        <p style="font-size: {theme.typography['small']['size']};
                  color: {theme.colors['text']};
                  margin: 0;">
            <strong>Note:</strong> The model's performance and generalizability are evaluated
            within this documented population. Results may not apply to populations
            outside this scope.
        </p>
    </div>
    """


def render_dataset_provenance_section(module):
    """Render dataset provenance section."""
    dataset = module.manifest.get("dataset", {})

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Dataset Source
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {dataset.get('source_name', '<em>Source documentation in progress</em>')}
            {f" ({dataset.get('dataset_name', '')} v{dataset.get('dataset_version', '')})"
             if dataset.get('dataset_name') else ''}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Cohort Description
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {dataset.get('cohort_description', '<em>Cohort documentation in progress</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            License and Access
        </h4>
        <p style="margin: 0;">
            {dataset.get('license_name', '<em>License documentation in progress</em>')}
            {f" — {dataset.get('access_notes', '')}" if dataset.get('access_notes') else ''}
        </p>
    </div>
    """


def render_features_section(module):
    """Render features and preprocessing section."""
    features = module.features
    features_count = len(features)
    required_count = len([f for f in features if f.get("required", False)])

    if features_count == 0:
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>Feature schema definition in progress.</p>
            <p style="margin-top: {theme.get_spacing(2)};">
                Schema version: {module.schema_version}
            </p>
        </div>
        """

    # Show feature summary
    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <p>This module uses {features_count} features ({required_count} required, {features_count - required_count} optional).</p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(3)} 0 {theme.get_spacing(2)} 0;">
            Preprocessing Summary
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {module.manifest.get('model', {}).get('preprocessing_summary', '<em>Preprocessing documentation in progress</em>')}
        </p>

        <p style="font-size: {theme.typography['small']['size']};
                  color: {theme.colors['text']};
                  margin: {theme.get_spacing(2)} 0 0 0;">
            Schema version: {module.schema_version}
        </p>
    </div>
    """


def render_split_design_section(module):
    """Render train/validation/test design section."""
    evaluations = module.manifest.get("evaluations", [])

    if not evaluations:
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>Split protocol documentation in progress.</p>
            <p style="margin-top: {theme.get_spacing(2)};">
                The evaluation protocol will follow leakage-safe principles:
                split before fitting transformations, fit preprocessing only on
                training data, and reserve a held-out test set for final evaluation.
            </p>
        </div>
        """

    # In Phase 2, evaluations are empty, so show framework
    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <p>Split design documentation in progress.</p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(3)} 0 {theme.get_spacing(2)} 0;">
            Planned Evaluation Protocol
        </h4>
        <ul style="margin: 0; padding-left: {theme.get_spacing(4)};">
            <li>Leakage-safe split before any preprocessing</li>
            <li>Training/validation/test splits with documented random seed</li>
            <li>Class counts recorded per split</li>
            <li>Cross-validation within training for model selection</li>
            <li>Held-out test set reserved for final evaluation only</li>
        </ul>
    </div>
    """


def render_model_section(module):
    """Render selected model and threshold section."""
    model_config = module.manifest.get("model", {})

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Algorithm
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {model_config.get('algorithm_name', '<em>Algorithm selection in progress</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Output Type
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {model_config.get('output_kind', 'score').title()}
            {f"(calibrated probability)" if model_config.get('probability_calibrated') else ""}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Decision Threshold
        </h4>
        <p style="margin: 0;">
            {model_config.get('threshold_value', '<em>Threshold selection in progress</em>')}
        </p>
    </div>
    """


def render_metrics_section(module):
    """Render measured metrics section."""
    evaluations = module.manifest.get("evaluations", [])

    if not evaluations:
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>Metrics reporting in progress.</p>
            <p style="margin-top: {theme.get_spacing(2)}; font-size: {theme.typography['small']['size']};">
                <strong>Note:</strong> Arogya Dristhi's measured results are distinguished
                from literature-reported results.
            </p>
        </div>
        """

    eval_item = evaluations[0]
    metrics = {m["metric_key"]: m["metric_value"] for m in eval_item.get("metrics", [])}
    if not metrics:
        metrics = {
            key: eval_item[key]
            for key in ("accuracy", "precision", "recall", "specificity", "f1", "roc_auc", "brier_score")
            if key in eval_item
        }

    # Load detailed evaluation report JSON if available for sample counts, class counts, CIs, and confusion matrix
    report_data = {}
    artifact_uri = module.manifest.get("model", {}).get("artifact_uri", "")
    if artifact_uri:
        parts = artifact_uri.split("/")
        if len(parts) >= 2:
            domain_key = parts[0]
            version = parts[1]
            report_path = settings.model_dir / domain_key / version / "evaluation_report.json"
            if report_path.exists():
                try:
                    import json
                    with open(report_path, "r", encoding="utf-8") as f:
                        report_data = json.load(f)
                except Exception:
                    pass

    external_eval = report_data.get("external_evaluation", {})
    selection_split = report_data.get("selection", {}).get("split_sizes", {})
    train_samples = report_data.get("train_samples", report_data.get("training_sample_count", "N/A"))
    train_classes = report_data.get("train_class_counts", report_data.get("training_class_counts", {}))
    val_samples = report_data.get("val_samples", selection_split.get("validation_added_to_final_fit", "N/A"))
    val_classes = report_data.get("val_class_counts", {})
    test_samples = eval_item.get("sample_count", report_data.get("test_samples", external_eval.get("sample_count", "N/A")))
    test_classes = report_data.get("test_class_counts", external_eval.get("class_counts", {}))

    test_metrics_obj = report_data.get("test_metrics", external_eval.get("metrics", {}))
    cm = test_metrics_obj.get("confusion_matrix", {})
    subgroups = test_metrics_obj.get("subgroup_analysis", {})

    metrics_html = f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Evaluation Cohort & Split Summary
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(2)} 0;">
            <strong>Split Protocol:</strong> {eval_item.get('split_description', 'Stratified split')} (Seed: {eval_item.get('split_seed', 'N/A')})<br>
            <strong>Training Set:</strong> {train_samples} samples (Class counts: {train_classes})<br>
            <strong>Validation Set:</strong> {val_samples} samples (Class counts: {val_classes})<br>
            <strong>Held-out Test Set:</strong> {test_samples} samples (Class counts: {test_classes})
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(4)} 0 {theme.get_spacing(2)} 0;">
            Held-Out Test Performance & Confusion Matrix
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(2)} 0;">
            <strong>Confusion Matrix:</strong><br>
            True Negatives (TN): {cm.get('tn', 'N/A')} | False Positives (FP): {cm.get('fp', 'N/A')}<br>
            False Negatives (FN): {cm.get('fn', 'N/A')} | True Positives (TP): {cm.get('tp', 'N/A')}
        </p>
        <ul style="margin: 0 0 {theme.get_spacing(3)} 0; padding-left: {theme.get_spacing(4)};">
            <li><strong>Accuracy:</strong> {metrics.get('accuracy', test_metrics_obj.get('accuracy', 'N/A'))}</li>
            <li><strong>Precision:</strong> {metrics.get('precision', test_metrics_obj.get('precision', 'N/A'))}</li>
            <li><strong>Recall / Sensitivity:</strong> {metrics.get('recall', test_metrics_obj.get('recall', 'N/A'))}</li>
            <li><strong>Specificity:</strong> {metrics.get('specificity', test_metrics_obj.get('specificity', 'N/A'))}</li>
            <li><strong>F1 Score:</strong> {metrics.get('f1', test_metrics_obj.get('f1', 'N/A'))}</li>
            <li><strong>ROC-AUC:</strong> {metrics.get('roc_auc', test_metrics_obj.get('roc_auc', 'N/A'))}</li>
        </ul>
    """

    # Add Confidence Intervals if available
    if "accuracy_ci" in test_metrics_obj:
        acc_ci = test_metrics_obj["accuracy_ci"]
        auc_ci = test_metrics_obj.get("roc_auc_ci", {})
        metrics_html += f"""
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(4)} 0 {theme.get_spacing(2)} 0;">
            Bootstrap Confidence Intervals (95%)
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            <strong>Accuracy 95% CI:</strong> [{acc_ci.get('ci_lower', 'N/A'):.4f}, {acc_ci.get('ci_upper', 'N/A'):.4f}]<br>
            <strong>ROC-AUC 95% CI:</strong> [{auc_ci.get('ci_lower', 'N/A'):.4f}, {auc_ci.get('ci_upper', 'N/A'):.4f}]
        </p>
        """

    # Add Subgroup Analysis if available
    if subgroups:
        metrics_html += f"""
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(4)} 0 {theme.get_spacing(2)} 0;">
            Subgroup Analysis
        </h4>
        <ul style="margin: 0 0 {theme.get_spacing(3)} 0; padding-left: {theme.get_spacing(4)};">
        """
        for sg_name, sg_vals in subgroups.items():
            metrics_html += f"<li><strong>{sg_name.title()} Subgroup (n={sg_vals.get('sample_count')}):</strong> Accuracy={sg_vals.get('accuracy'):.4f}, ROC-AUC={sg_vals.get('roc_auc'):.4f}</li>"
        metrics_html += "</ul>"

    metrics_html += f"""
        <p style="margin-top: {theme.get_spacing(3)}; font-size: {theme.typography['small']['size']}; color: {theme.colors['text']};">
            <strong>Note:</strong> Arogya Dristhi evaluation results are generated from local held-out test splits. Model outputs are uncalibrated model scores and are not diagnoses or causal claims.
        </p>
    </div>
    """
    return metrics_html


def render_calibration_section(module):
    """Render calibration and uncertainty section."""
    model_config = module.manifest.get("model", {})
    output_kind = model_config.get("output_kind", "score")
    is_calibrated = model_config.get("probability_calibrated", False)

    if output_kind != "probability":
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>This model outputs a <strong>{output_kind}</strong>, not a calibrated probability.</p>
            <p style="margin-top: {theme.get_spacing(2)};">
                Calibration assessment is not required for {output_kind} outputs.
                The interface will label the output appropriately to avoid
                misinterpretation as a personal probability.
            </p>
        </div>
        """

    if not is_calibrated:
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>Probability calibration assessment in progress.</p>
            <p style="margin-top: {theme.get_spacing(2)};">
                Before displaying probabilities, calibration will be assessed using:
                <ul style="margin: {theme.get_spacing(1)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Brier score and reliability plots</li>
                    <li>Calibration method and evaluation data documentation</li>
                    <li>Uncertainty quantification approach</li>
                </ul>
            </p>
        </div>
        """

    # Will be populated with calibration details in later phases
    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <p>{model_config.get('calibration_summary', 'Calibration details will be documented here.')}</p>
    </div>
    """


def render_explanation_section(module):
    """Render explanation method section."""
    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Primary Method
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            SHAP (SHapley Additive exPlanations) for compatible tabular models
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Explanation Scope
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            Describes which inputs influenced <em>this model's</em> output for
            <em>this specific prediction</em>. Explanations show model behavior,
            not causal effects, medical reasoning, or proof that changing a
            feature changes health risk.
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: {theme.get_spacing(3)} 0 {theme.get_spacing(2)} 0;">
            Global Feature Importance
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            For registered model artifacts, global feature importance shows which
            features were most influential <em>overall</em> in the trained model,
            measured via SHAP absolute mean values across the training dataset.
            This differs from per-prediction explanations and does not imply
            causality or population-level health significance.
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Stability and Limitations
        </h4>
        <p style="margin: 0;">
            Explanation stability will be evaluated under small valid input
            perturbations where feasible. Known limitations will be documented.
            LIME may be added as a secondary comparison only if the method is
            documented and its variability is communicated.
        </p>
    </div>
    """


def render_subgroup_section(module):
    """Render subgroup evidence section."""
    if module.domain_key == "diabetes":
        diabetes_note = f"""
        <p style="margin-top: {theme.get_spacing(2)};">
            <strong>Diabetes-specific consideration:</strong> If using a dataset
            with narrow population characteristics (e.g., Pima dataset),
            subgroup evidence limitations will be explicitly stated.
        </p>
        """
    else:
        diabetes_note = ""

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <p>Subgroup evidence assessment in progress.</p>
        <p style="margin-top: {theme.get_spacing(2)};">
            When the dataset supports it and it is appropriate to do so,
            subgroup performance will be reported for relevant groups.
            When subgroup evidence is unavailable, this will be explicitly
            stated as "Not evaluated" or "Not available," not left as blank
            placeholders.
        </p>
        {diabetes_note}
    </div>
    """


def render_limitations_section(module):
    """Render limitations section."""
    limitations = module.limitations

    if not limitations:
        return f"""
        <div style="font-size: {theme.typography['body']['size']};
                    line-height: {theme.typography['body']['line_height']};
                    color: {theme.colors['text']};">
            <p>Limitations documentation in progress.</p>
            <p style="margin-top: {theme.get_spacing(2)};">
                This section will document:
                <ul style="margin: {theme.get_spacing(1)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Dataset representativeness constraints</li>
                    <li>Missing external validation if not performed</li>
                    <li>Unavailable subgroup evidence</li>
                    <li>Explanation stability and interpretation boundaries</li>
                    <li>Any other model or evidence limitations</li>
                </ul>
            </p>
        </div>
        """

    limitations_html = "".join([f"<li>{limitation}</li>" for limitation in limitations[:10]])  # First 10 limitations

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <ul style="margin: 0; padding-left: {theme.get_spacing(4)};">
            {limitations_html}
        </ul>
    </div>
    """


def render_global_feature_importance_section(module):
    """Render global feature importance wrapper section."""
    return render_global_feature_importance(module)


def render_performance_graph(module):
    """Plot documented evaluation metrics for this domain only."""
    evaluations = module.manifest.get("evaluations", [])
    if not evaluations:
        st.info("A performance graph is unavailable because this model has no registered evaluation metrics.")
        return

    evaluation = evaluations[0]
    values = {item["metric_key"]: item["metric_value"] for item in evaluation.get("metrics", [])}
    if not values:
        values = {
            key: evaluation[key]
            for key in ("accuracy", "precision", "recall", "specificity", "f1", "roc_auc")
            if isinstance(evaluation.get(key), (int, float))
        }
    display_order = ("accuracy", "precision", "recall", "specificity", "f1", "roc_auc")
    rows = [{"Metric": key.replace("_", " ").title(), "Score": float(values[key])}
            for key in display_order if key in values and isinstance(values[key], (int, float))]
    if not rows:
        st.info("A performance graph is unavailable because this report contains no plottable metrics.")
        return

    st.caption(evaluation.get("evaluation_label") or evaluation.get("evaluation_stage", "Registered evaluation"))
    st.bar_chart(pd.DataFrame(rows), x="Metric", y="Score", horizontal=True,
                 color=theme.colors["primary"], x_label="Metric score", y_label="")
    st.caption("Scores range from 0 to 1. These are this model's documented cohort metrics, not a comparison between domains. Higher is not always preferable for every metric; see the report and limitations.")


def render_reproduction_section(module):
    """Render reproduction information section."""
    model_config = module.manifest.get("model", {})

    return f"""
    <div style="font-size: {theme.typography['body']['size']};
                line-height: {theme.typography['body']['line_height']};
                color: {theme.colors['text']};">
        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Model Version
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            {model_config.get('version', '<em>Version assignment pending</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Artifact Information
        </h4>
        <p style="margin: 0 0 {theme.get_spacing(3)} 0;">
            Artifact: {model_config.get('artifact_uri', '<em>Artifact path pending</em>')}<br>
            SHA-256: {model_config.get('artifact_sha256', '<em>Checksum pending</em>')}
        </p>

        <h4 style="font-size: {theme.typography['h4']['size']};
                  font-weight: {theme.typography['h4']['weight']};
                  line-height: {theme.typography['h4']['line_height']};
                  margin: 0 0 {theme.get_spacing(2)} 0;">
            Schema Version
        </h4>
        <p style="margin: 0;">
            {module.schema_version}
        </p>
    </div>
    """

    # Information sections (DESIGN.md section 5.9)
    sections = [
        {
            "title": "Intended Use and Target",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>For each module, this section will describe:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Plain-language target definition</li>
                    <li>Prediction task and positive class meaning</li>
                    <li>Educational/research scope and intended use</li>
                    <li>What the estimate can and cannot establish</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Target definitions in progress for all modules.
                </p>
            </div>
            """,
        },
        {
            "title": "Eligible Population",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Documented population scope including:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Evaluated population from the dataset</li>
                    <li>Inclusion/exclusion criteria</li>
                    <li>Demographic characteristics where available</li>
                    <li>Limitations for generalizability</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Population documentation pending dataset selection.
                </p>
            </div>
            """,
        },
        {
            "title": "Dataset Provenance and Cohort",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Dataset information following PRD requirements:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Source, version/date, and license/access terms</li>
                    <li>Cohort description and collection setting</li>
                    <li>Label definition and feature provenance</li>
                    <li>Missingness and known selection biases</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Dataset selection and documentation in progress.
                </p>
            </div>
            """,
        },
        {
            "title": "Features and Preprocessing",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Feature schema and preprocessing details:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Supported feature keys, units, and ranges</li>
                    <li>Required and optional inputs</li>
                    <li>Preprocessing steps (fitted only on training data)</li>
                    <li>Missing-value policy</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Feature schemas under development.
                </p>
            </div>
            """,
        },
        {
            "title": "Train/Validation/Test Design",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Leakage-safe evaluation protocol:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Split construction and random seed</li>
                    <li>Class counts per split</li>
                    <li>Cross-validation within training where used</li>
                    <li>Reserved test set usage</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Split protocols to be defined with datasets.
                </p>
            </div>
            """,
        },
        {
            "title": "Selected Model and Threshold",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Model selection and decision threshold:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Algorithm name and implementation details</li>
                    <li>Model selection rationale and validation criterion</li>
                    <li>Operating threshold (if used) and its meaning</li>
                    <li>Model version and artifact identification</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Models to be selected after dataset preparation.
                </p>
            </div>
            """,
        },
        {
            "title": "Measured Metrics",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Evaluation metrics reported separately:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Confusion matrix and class-specific metrics</li>
                    <li>Accuracy, precision, recall/sensitivity, specificity</li>
                    <li>F1, ROC-AUC, PR-AUC where appropriate</li>
                    <li>Confidence intervals or uncertainty estimates</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Note:</strong> Arogya Dristhi's measured results will be distinguished
                    from literature-reported results.
                </p>
            </div>
            """,
        },
        {
            "title": "Calibration and Uncertainty",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Probability quality assessment:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Calibration method and evaluation data</li>
                    <li>Brier score and reliability plots if assessed</li>
                    <li>Uncertainty quantification approach</li>
                    <li>When output is a score vs. calibrated probability</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Calibration assessment to be performed
                    if probabilities are displayed.
                </p>
            </div>
            """,
        },
        {
            "title": "Explanation Method",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Feature explanation approach:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>SHAP as primary method for compatible tabular models</li>
                    <li>Explanation scope (model behavior, not causal)</li>
                    <li>Stability limitations and evaluation</li>
                    <li>LIME as optional secondary comparison if documented</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Note:</strong> Explanations describe which inputs influenced
                    this model's output, not why a person is at risk.
                </p>
            </div>
            """,
        },
        {
            "title": "Subgroup Evidence",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Performance across relevant subgroups:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Subgroup analysis when dataset supports it</li>
                    <li>Explicit statement when subgroup evidence is unavailable</li>
                    <li>Fairness considerations and limitations</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Current status:</strong> Subgroup evidence to be evaluated
                    after base model development.
                </p>
            </div>
            """,
        },
        {
            "title": "Limitations",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Model and evidence limitations:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Dataset representativeness constraints</li>
                    <li>Missing external validation if not performed</li>
                    <li>Unavailable subgroup evidence</li>
                    <li>Explanation stability and interpretation boundaries</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Note:</strong> Limitations will be stated explicitly,
                    not left as blank placeholders.
                </p>
            </div>
            """,
        },
        {
            "title": "Reproduction Information",
            "content": f"""
            <div style="font-size: {typography['body']['size']};
                        line-height: {typography['body']['line_height']};
                        color: {colors['text']};">
                <p>Information to support reproducibility:</p>
                <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                    <li>Training configuration and code/data version identifiers</li>
                    <li>Random seeds and feature schema version</li>
                    <li>Model artifact version and checksum</li>
                    <li>Access to dataset subject to licensing terms</li>
                </ul>
                <p style="margin-top: {theme.get_spacing(3)};">
                    <strong>Note:</strong> Restricted datasets remain outside
                    public version control.
                </p>
            </div>
            """,
        },
    ]

    # Render all sections
    for i, section in enumerate(sections):
        card(
            title=section["title"],
            content=section["content"],
            margin_bottom=theme.get_spacing(4),
        )

    # Navigation card
    card(
        title="Explore Other Pages",
        content=f"""
        <div style="font-size: {typography['body']['size']};
                    line-height: {typography['body']['line_height']};
                    color: {colors['text']};">
            <p>Visit other Arogya Dristhi pages:</p>
            <ul style="margin: {theme.get_spacing(2)} 0; padding-left: {theme.get_spacing(4)};">
                <li><a href="?page=Home" style="color: {colors['primary']}; text-decoration: none;">Home</a> - Domain selection and project overview</li>
                <li><a href="?page=Cardiovascular" style="color: {colors['primary']}; text-decoration: none;">Cardiovascular</a> - Module status and requirements</li>
                <li><a href="?page=Diabetes" style="color: {colors['primary']}; text-decoration: none;">Diabetes</a> - Module status and population considerations</li>
                <li><a href="?page=Lifestyle" style="color: {colors['primary']}; text-decoration: none;">Lifestyle</a> - Evidence gate requirements</li>
            </ul>
        </div>
        """,
        action_label="Return to Home",
        action_url="?page=Home",
    )


if __name__ == "__main__":
    main()
