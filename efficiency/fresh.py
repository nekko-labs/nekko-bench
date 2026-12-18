import json
from pathlib import Path
from hybrid import embed, DOCS, lookup

ROOT = Path(__file__).parent / 'studies' / 'decision'
QUERIES = {
    'check_reply':['Which validation method routes a response by evaluation kind?', 'Select the grader for a generated answer', 'Does the answer satisfy the requested check?'],
    'is_url':['Determine if the input location uses HTTP or HTTPS','Can this address be loaded from the web?', 'Distinguish a network link from a disk path'],
    '_is_str':['Is this value nonempty text?', 'Guard against null, numbers and blank strings','Test if stripping spaces leaves characters'],
    'rename_correct':['Is this refactoring response equivalent to the reference after identifier substitution?', 'Ignore surrounding markdown when comparing the renamed program', 'Verify an edited snippet ignoring outer whitespace'],
    'html_complete':['Was the generated page finished inside a markdown fence?', 'Find a closing HTML element in a code block', 'Did the website generator finish the document?'],
}


def calculate():
    vectors = {k:embed('search_document: '+k+'\n'+v) for k,v in DOCS.items()}
    for name,phrases in QUERIES.items():
        for q in phrases:
            v = embed('search_query: '+q)
            best = max(vectors,key=lambda k:sum(a*b for a,b in zip(v,vectors[k])))
            hit = lookup(q)
            yield dict(query=q,target=name,fts=hit[0] if hit else None,dense=best)


if __name__ == '__main__':
    ROOT.mkdir(exist_ok=True)
    with (ROOT/'fresh.jsonl').open('x', newline='\n') as out:
        for row in calculate():
            print(json.dumps(row),file=out)
