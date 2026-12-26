"""Small reproducible Georgian retrieval smoke set, not a quality benchmark."""
import json
from pathlib import Path
from app import chunks_from_pages, retrieve
from semantic import encoder, search

pages = [
    'წიგნის გატანა შესაძლებელია 14 დღით. ვადის გაგრძელება ერთხელ, დამატებით 7 დღით არის შესაძლებელი.',
    'ბიბლიოთეკა მუშაობს ორშაბათიდან პარასკევის ჩათვლით, 09:00-დან 18:00-მდე.',
    'რეგისტრაციისთვის საჭიროა სტუდენტური ბარათი.',
    'პაროლის აღსადგენად გამოიყენეთ შესვლის გვერდზე ღილაკი: პაროლის აღდგენა.',
]
cases = [
    ('რამდენ ხანს შემიძლია წიგნის დატოვება?', 1),
    ('როდის იკეტება ბიბლიოთეკა?', 2),
    ('როგორ დავრეგისტრირდე?', 3),
    ('დამავიწყდა პაროლი, როგორ შევიდე ანგარიშში?', 4),
    ('რა ღირს ბიბლიოთეკის წევრობა?', None),
    ('ვინ მოიგო ფეხბურთის მსოფლიო ჩემპიონატი?', None),
]

if __name__ == '__main__':
    chunks = chunks_from_pages(pages)
    vectors = encoder().encode([c['text'] for c in chunks], 'passage: ')
    results = []
    for question, expected in cases:
        keyword = retrieve(question, chunks)
        semantic = search(question, chunks, vectors)
        all_scores = search(question, chunks, vectors, threshold=-1)
        results.append({'question': question, 'expected_page': expected,
                        'keyword_page': keyword[0]['page'] if keyword else None,
                        'semantic_page': semantic[0]['page'] if semantic else None,
                        'top_similarity': all_scores[0]['similarity']})
    result = {'description': 'Six handcrafted Georgian smoke cases, not a held-out benchmark.',
              'threshold': 0.80, 'cases': results,
              'keyword_correct': sum(r['keyword_page'] == r['expected_page'] for r in results),
              'semantic_correct': sum(r['semantic_page'] == r['expected_page'] for r in results)}
    path = Path(__file__).resolve().parents[1] / 'evaluation.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=True, indent=2))
