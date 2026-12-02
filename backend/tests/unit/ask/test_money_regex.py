from clauseguard.ask.answer import MONEY_RE


def amounts(text):
    return [m.group() for m in MONEY_RE.finditer(text)]


def test_currency_code_with_comma_is_not_an_amount():
    s = 'The liability cap is $500,000 USD, as the contract states "shall not exceed $500,000 USD" [4.0].'
    assert amounts(s) == ["$500,000", "$500,000"]


def test_real_amounts_still_match():
    assert amounts("Rs. 18,50,000 plus 3,33,000") == ["Rs. 18,50,000"]
    assert amounts("fee of $600,000.00") == ["$600,000.00"]
    assert amounts("EUR 500 and \u00a3250 and \u20ac40") == ["EUR 500", "\u00a3250", "\u20ac40"]
