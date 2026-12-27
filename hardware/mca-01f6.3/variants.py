lite=set('R25 R26 U9'.split())
full=set('U2 U4 U6 C14 C15 C12 C18 C19 C20 C22 R6 R15 R16 R19 J6'.split())
optional=set('U7 R17 J5 R18 C21'.split())
def fitted(ref,variant):
    assert variant in ('Lite','Full')
    return ref not in optional | (full if variant=='Lite' else lite)
