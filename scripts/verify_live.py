import urllib.request
import json
import sys

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

def verify_live():
    print("Testing live endpoints...")
    # 1. Test frontend
    res = urllib.request.urlopen('http://127.0.0.1:5000/')
    html = res.read().decode('utf-8')
    assert 'data-theme="light"' in html, "Default theme should be light"
    assert 'downloadPdfBtn' in html, "downloadPdfBtn should be in index.html"
    assert 'localityExplorerSelect' in html, "localityExplorerSelect should be in index.html"
    print("[PASS] Frontend HTML loaded with light theme and new components")

    # 2. Test predict API
    req = urllib.request.Request(
        'http://127.0.0.1:5000/api/predict',
        data=json.dumps({'location': 'Whitefield, Bengaluru', 'total_sqft': 1500, 'bhk': 3, 'bath': 2}).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res = urllib.request.urlopen(req)
    pred = json.loads(res.read().decode('utf-8'))
    assert pred['success'] is True
    assert 'data_availability' in pred, "Missing data_availability"
    assert 'transparent_limitations' in pred, "Missing transparent_limitations"
    print(f"[PASS] Prediction API returns Grade: {pred['data_availability']['valuation_grade']}")

    # 3. Test PDF generation API
    req_pdf = urllib.request.Request(
        'http://127.0.0.1:5000/api/predict/pdf',
        data=json.dumps(pred).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    res_pdf = urllib.request.urlopen(req_pdf)
    pdf_data = res_pdf.read()
    assert pdf_data.startswith(b'%PDF'), "PDF data should begin with %PDF header"
    print(f"[PASS] PDF Prediction API returned valid PDF byte stream ({len(pdf_data)} bytes)")

    # 4. Test History & History PDF API
    res_hist = urllib.request.urlopen('http://127.0.0.1:5000/api/history?limit=1')
    hist = json.loads(res_hist.read().decode('utf-8'))
    if hist['history']:
        record_id = hist['history'][0]['id']
        res_hpdf = urllib.request.urlopen(f'http://127.0.0.1:5000/api/history/{record_id}/pdf')
        hpdf_data = res_hpdf.read()
        assert hpdf_data.startswith(b'%PDF'), "History PDF should begin with %PDF header"
        print(f"[PASS] History PDF endpoint returned valid PDF ({len(hpdf_data)} bytes) for record #{record_id}")

    # 5. Test Insights API
    res_ins = urllib.request.urlopen('http://127.0.0.1:5000/api/insights')
    ins = json.loads(res_ins.read().decode('utf-8'))
    assert 'locality_benchmarks' in ins['insights'], "Missing locality_benchmarks"
    assert 'metro_comparisons' in ins['insights'], "Missing metro_comparisons"
    print(f"[PASS] Insights API returned {len(ins['insights']['locality_benchmarks'])} locality benchmarks and {len(ins['insights']['metro_comparisons'])} metro comparisons")
    print("ALL LIVE ENDPOINT CHECKS PASSED 100%!")

if __name__ == '__main__':
    verify_live()
