#!/usr/bin/env python3
"""Fast offline regression test suite for the autonomous daily pipeline (zero network/Chromium needed).

  python3 scripts/daily/test_pipeline.py
"""
import copy, json, os, sys, tempfile
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, comments, metadata, pick, post, qa


def test_catalogue_matches_objects_js():
    cat = common.catalogue()
    js = open(os.path.join(common.ROOT, 'codefilm', 'objects', 'objects.js'), encoding='utf-8').read()
    assert len(cat['objects']) >= 45, f'expected >=45 objects, got {len(cat["objects"])}'
    for o in cat['objects']:
        oid = o['id']
        assert (f'  {oid}:' in js), f'catalogue object "{oid}" missing from objects.js'
        assert o.get('fact'), f'"{oid}" missing fact'
        assert o.get('scale_fact'), f'"{oid}" missing scale_fact'
    print(f'PASS test_catalogue_matches_objects_js ({len(cat["objects"])} objects verified)')


def test_comment_matcher():
    ids = [o['id'] for o in common.catalogue()['objects'] if o.get('approved')]
    cases = [
        ('Please slice Minecraft bedrock next!!', 'bedrock'),
        ('Do an onion so chef cries lol', 'onion'),
        ('Try a Nokia 3310', 'nokia'),
        ('cut a pomegranate please', 'pomegranate'),
        ('What about Jupiter?', 'jupiter'),
        ('best channel in the world!', None),
        ('hahaha so satisfying', None),
    ]
    for txt, want in cases:
        got = comments.match_object(txt, ids)
        assert got == want, f'match_object({txt!r}) = {got!r}, want {want!r}'
    print('PASS test_comment_matcher')


def test_picker_requests_and_modes():
    cat, cfg = common.catalogue(), common.config()
    reqs = {'matched': [{'comment_id': 'c1', 'obj': 'pomegranate', 'author': '@testfan', 'likes': 42, 'text': 'slice pomegranate', 'used': False}]}
    ep = pick.pick_day('2026-12-25', [], cat, cfg, {}, reqs=reqs)
    assert ep['obj'] == 'pomegranate' and ep['mode'] == 'request' and ep['requester'] == '@testfan'
    assert reqs['matched'][0]['used'] is True
    print('PASS test_picker_requests_and_modes')


def test_metadata_all_modes():
    fake_info = {'name': 'Mango', 'finalCubes': 142_000_000, 'rounds': [{'cuts': 40}, {'cuts': 1200}]}
    # test on the 4 planned showcase dates in daily/episodes.json (onion, bedrock, mango-cake, pluto)
    for d, want_mode in [('2026-12-10', 'standard'), ('2026-12-11', 'unbreakable'), ('2026-12-12', 'cake'), ('2026-12-13', 'standard')]:
        md = metadata.build(d, fake_info)
        assert md['mode'] == want_mode, f'{d}: got mode {md["mode"]}, want {want_mode}'
        assert 10 <= len(md['title']) <= 100
        assert len(','.join(md['tags'])) <= 500
    print('PASS test_metadata_all_modes')


def test_buffer_fallback_logic():
    import datetime as dt
    led = {'episodes': [
        {'date': '2026-12-20', 'obj': 'onion', 'status': 'failed'},
        {'date': '2026-12-21', 'obj': 'mango', 'status': 'approved', 'release': 'ep-2026-12-21'},
        {'date': '2026-12-22', 'obj': 'pluto', 'status': 'approved', 'release': 'ep-2026-12-22'},
    ]}
    # dry run shouldn't mutate
    post.DRY = True
    snap = copy.deepcopy(led)
    post.apply_buffer_fallback(led, dt.date(2026, 12, 20), {'upload_days_ahead': 2})
    assert led == snap
    print('PASS test_buffer_fallback_logic')


def test_pixel_qa_catches_black_glitch():
    with tempfile.TemporaryDirectory() as td:
        sheet = os.path.join(td, 'contact.jpg')
        thumb = os.path.join(td, 'thumb.jpg')
        # bright contact sheet except tile #10 is near-black (simulating dark-blob glitch)
        arr = np.random.randint(80, 200, (960, 1620, 3), dtype=np.uint8)
        arr[480:960, 1080:1350, :] = 10   # dark glitch tile
        Image.fromarray(arr).save(sheet)
        Image.fromarray(np.random.randint(30, 240, (1920, 1080, 3), dtype=np.uint8)).save(thumb)
        checks = []
        qa.pixel_visual_checks(sheet, thumb, lambda n, ok, d='': checks.append((n, ok, d)))
        dark_chk = next(c for c in checks if 'dark-blob' in c[0])
        assert dark_chk[1] is False, f'expected dark-blob check to FAIL, got {dark_chk}'
        # clean sheet should PASS
        arr[480:960, 1080:1350, :] = np.random.randint(80, 200, (480, 270, 3), dtype=np.uint8)
        Image.fromarray(arr).save(sheet)
        checks2 = []
        qa.pixel_visual_checks(sheet, thumb, lambda n, ok, d='': checks2.append((n, ok, d)))
        assert all(c[1] for c in checks2), f'expected clean sheet to PASS, got {checks2}'
    print('PASS test_pixel_qa_catches_black_glitch')


if __name__ == '__main__':
    test_catalogue_matches_objects_js()
    test_comment_matcher()
    test_picker_requests_and_modes()
    test_metadata_all_modes()
    test_buffer_fallback_logic()
    test_pixel_qa_catches_black_glitch()
    print('ALL PIPELINE TESTS PASSED')
