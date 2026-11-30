from marketrag.retrieval.route import route


def test_company_and_annual():
    r = route("How much did Apple spend buying back its own stock in fiscal 2026?")
    assert r.tickers == ["AAPL"] and r.form_type == "10-K"


def test_quarter_goes_to_10q():
    r = route("What were Goldman Sachs's total net revenues for the first nine months of 2026?")
    assert r.tickers == ["GS"] and r.form_type == "10-Q"


def test_unknown_company_no_filter():
    r = route("What is Tesla's 2025 revenue?")
    assert r.tickers is None and r.form_type is None


def test_conflicting_period_cues_no_form_filter():
    r = route("How did JPMorgan's results for the year compare with the fourth quarter?")
    assert r.form_type is None


def test_bare_year_means_full_year():
    r = route("What return on common equity did JPMorgan report for 2025?")
    assert r.tickers == ["JPM"] and r.form_type == "10-K"


def test_bare_year_with_quarter_cue_stays_unfiltered():
    r = route("What were Goldman Sachs's revenues in 2026 for the third quarter?")
    assert r.form_type is None
