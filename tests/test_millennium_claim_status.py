from imia.millennium_claim_status import STATUS_AS_OF, get_status_record, list_status_records, status_snapshot


def test_status_snapshot_covers_six_tracks():
    records = list_status_records()
    assert len(records) == 6
    assert len({item['problem_id'] for item in records}) == 6


def test_rh_and_navier_announcements_are_not_treated_as_solutions():
    for problem_id in ('riemann-hypothesis', 'navier-stokes'):
        record = get_status_record(problem_id)
        assert record['review_state'] == 'ANNOUNCEMENT_UNDER_CMI_MONITORING'
        assert 'not represented as prize acceptance' in record['qualification']


def test_remaining_four_are_labeled_unsolved_in_snapshot():
    for problem_id in ('yang-mills-mass-gap', 'hodge-conjecture', 'birch-swinnerton-dyer', 'p-vs-np'):
        assert get_status_record(problem_id)['cmi_page_label'] == 'UNSOLVED'


def test_status_snapshot_is_dated_and_carries_safeguards():
    report = status_snapshot()
    assert report['status_as_of'] == STATUS_AS_OF
    assert len(report['records']) == 6
    assert any('not independent proof verification' in x for x in report['safeguards'])


def test_unknown_problem_fails_closed():
    try:
        get_status_record('unknown')
    except KeyError:
        pass
    else:
        raise AssertionError('unknown problem ID must raise KeyError')
