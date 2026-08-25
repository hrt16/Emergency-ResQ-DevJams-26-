"""Unit tests for the Cash-Rule Logic."""

import pytest
from tools.simulate_mobile_node import evaluate_cash_rule


def test_explicit_cash_in_hindi():
    # "Aaj 300 rupaye cash mila" has explicit 'cash' -> is_cash_confirmed=True, prompt_triggered=False
    state = evaluate_cash_rule("Aaj 300 rupaye cash mila")
    assert state["is_cash_confirmed"] is True
    assert state["prompt_triggered"] is False
    assert state["payment_mode"] == "CASH"


def test_explicit_nakad_in_hindi():
    # "500 rupaye nakad diye" has explicit 'nakad' -> is_cash_confirmed=True, prompt_triggered=False
    state = evaluate_cash_rule("500 rupaye nakad diye customer ne")
    assert state["is_cash_confirmed"] is True
    assert state["prompt_triggered"] is False
    assert state["payment_mode"] == "CASH"


def test_transaction_without_explicit_cash_triggers_prompt():
    # "Customer paid 500 rupees" mentions money but lacks 'cash'/'nakad' -> prompt_triggered=True
    state = evaluate_cash_rule("Customer paid 500 rupees for items")
    assert state["is_cash_confirmed"] is False
    assert state["prompt_triggered"] is True
    assert state["payment_mode"] == "UNSPECIFIED"


def test_general_non_transaction_speech():
    # General chatter without financial context -> no cash, no prompt
    state = evaluate_cash_rule("The weather is cloudy today")
    assert state["is_cash_confirmed"] is False
    assert state["prompt_triggered"] is False
