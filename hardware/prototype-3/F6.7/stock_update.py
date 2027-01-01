"""Pack quantities for the components-only order. Unit prices exclude VAT."""
from decimal import Decimal as D, ROUND_HALF_UP

packs = {
    'RC1206FR-0710RL': 25, 'RC1206FR-07100RL': 50, 'RMCF1206FT220R': 25,
    'RC1206FR-07330RL': 25, 'RC1206FR-07470RL': 25, 'RC1206FR-071KL': 50,
    'RC1206FR-0710KL': 50, 'RC1206FR-0722KL': 25, 'RC1206FR-07100KL': 50,
    'RC1206FR-071ML': 25,
    'WSL1206R0330FEA': 5, 'RC1206JR-070RL': 20, 'RMCF1206FT2K20': 25,
    'RC1206FR-074K7L': 25, 'RC1206FR-0747KL': 25, 'RC1206FR-078K66L': 10,
    'RC1206FR-0712K7L': 10, 'C1206C201J5GACTU': 5, 'C1206C271J5GAC7800': 5,
    'C1206C471J5GACTU': 5, 'C1206C561J5GACTU': 5, 'C1206C681J5GAC': 5,
    'C1206C472J5GACTU': 5, 'C1206C153J5GACTU': 5, 'C1206C224K5RACTU': 10,
    'C1206C474K5RACTU': 10, 'GRM32DR71E475KA61L': 5, 'C1206C475K3RACTU': 5,
}
tiers = {
    'RC1206FR-0710RL': ('0.029', 'https://gr.mouser.com/en/ProductDetail/YAGEO/RC1206FR-0710RL?qs=sGAEpiMZZMtG0KNrPCHnjYyMIdpzSeN60%2FJKUx97Bc8%3D'),
    'RC1206FR-0722KL': ('0.027', 'https://www.mouser.de/en/c/passive-components/resistors/film-resistors/thick-film-resistors-smd/?case+code+-+in=1206&resistance=22+kOhms'),
    'RC1206FR-078K66L': ('0.022', ''),
    'RC1206FR-074K7L': ('0.027', 'https://eu.mouser.com/en/ProductDetail/YAGEO/RC1206FR-074K7L?qs=sGAEpiMZZMtlubZbdhIBIA%2FbwdaGwAn1HTtS9ddAhME%3D'),
    'RC1206JR-070RL': ('0.017', 'https://nl.mouser.com/en/ProductDetail/YAGEO/RC1206JR-070RL?qs=sGAEpiMZZMtG0KNrPCHnjYyMIdpzSeN6PC1bk0cbkCo%3D'),
    'C1206C224K5RACTU': ('0.179', 'https://www.mouser.de/de/ProductDetail/KEMET/C1206C224K5RACTU?qs=tl6yqnxyPsFIfT4Dl5cBag%3D%3D'),
    'RC1206FR-0712K7L': ('0.047', 'https://www.digikey.be/en/products/detail/yageo/RC1206FR-0712K7L/728522'),
}

def update(src):
    src[:] = [r for r in src if r[1] != 'Satkit 680']
    for code, value in [('10R','10'), ('4K7','4.7k'), ('22K','22k')]:
        src.append(['Inventory',f'RC1206FR-07{code}L','0',f'{value} Ω 1% 1206','','','','0','0','','General-purpose stock only.',''])
    changes = []
    for r in src:
        m = r[1]
        if m not in packs:
            continue
        old, cost = int(r[2]), D(r[8])
        r[2] = str(packs[m])
        if m in tiers:
            r[7], url = tiers[m]
            r[11] = url or r[11]
            r[9] = 'DigiKey proxy • check Mouser' if 'digikey' in url else 'Mouser EU region • 10+'
        else:
            r[9] += ' • prior unit price'
        r[8] = str((D(r[7])*packs[m]).quantize(D('.01'), rounding=ROUND_HALF_UP))
        changes.append([m,r[3],old,packs[m],float(cost),float(D(r[8])),float(D(r[8])-cost),r[9],r[11]])
    assert len(changes) == len(packs) and {c[0] for c in changes} == set(packs)
    return changes
