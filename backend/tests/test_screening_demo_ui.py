from streamlit.testing.v1 import AppTest


def guidance_page():
    import streamlit as st
    import streamlit_app

    flow = st.session_state.setdefault("test_flow", {})
    streamlit_app.screening_guidance("test", flow)


def test_guidance_presets_reset_fields_and_previous_results():
    app = AppTest.from_function(guidance_page, default_timeout=15).run()
    assert not app.exception
    app.button(key="test_guidance_demo_2").click().run()
    assert not app.exception
    assert app.number_input(key="test_guidance_age").value == 59
    assert app.checkbox(key="test_guidance_diabetes_family_history").value is True
    app.session_state["test_flow"]["screening_guidance_result"] = {"stale": True}
    app.button(key="test_guidance_demo_3").click().run()
    assert not app.exception
    assert app.number_input(key="test_guidance_age").value == 48
    assert app.checkbox(key="test_guidance_diabetes_family_history").value is False
    assert app.checkbox(key="test_guidance_sleep_symptoms").value is True
    assert "screening_guidance_result" not in app.session_state["test_flow"]
