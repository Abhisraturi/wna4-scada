"""Vector illustration for the stack monitoring header."""
def skyline():
    parts=['''<svg viewBox="0 0 780 220" preserveAspectRatio="xMaxYMax slice" xmlns="http://www.w3.org/2000/svg"><defs><pattern id="mesh" width="26" height="26" patternUnits="userSpaceOnUse"><path d="M26 0H0V26" fill="none" stroke="#93deec" stroke-opacity=".11"/></pattern><linearGradient id="steel"><stop stop-color="#164458"/><stop offset=".6" stop-color="#287085"/><stop offset="1" stop-color="#15394e"/></linearGradient></defs><rect width="780" height="220" fill="url(#mesh)"/><circle cx="590" cy="173" r="143" fill="#32cbbb" opacity=".09"/><circle cx="590" cy="173" r="143" fill="none" stroke="#77d0cf" stroke-opacity=".25" stroke-dasharray="3 6"/>''']
    def path(d,stroke='#6eb7c3',fill='none',width=1):
        parts.append(f'<path d="{d}" stroke="{stroke}" stroke-width="{width}" fill="{fill}"/>')
    for j in range(39):
        path(f'M{j*21} 220V{133+(j*79)%53}h22V220','#266478','#195065')
    for x,y in [(242,117),(408,78),(695,90),(752,60)]:
        parts.append(f'<g opacity=".66" transform="translate({x} {y})">')
        path('M0 160V0h9v160M-4 160V-8M-8 15H13M-8 33H13M-8 51H13','#4b9ca9','#10344c')
        parts.append('</g>')
    for x,y,w in [(305,148,90),(654,137,82),(493,155,95),(204,181,75)]:
        parts.append(f'<g transform="translate({x} {y})">')
        path(f'M0 100V0Q{w/2} -30 {w} 0V100M0 0h{w}M0 9h{w}','#76b9c7','url(#steel)')
        path('M10 80V-9h7v89')
        for j in range(12):path(f'M10 {j*6}h7')
        parts.append('</g>')
    for x,y,w in [(451,59,20),(598,24,30)]:
        parts.append(f'<g transform="translate({x} {y})">')
        path(f'M-6 200L0 0h{w}l6 200','#a2d4df','url(#steel)')
        for j in range(3):path(f'M-{j+.3} {j*32+1}h{w+2*j+.6}v14h-{w+2*j+.6}z','none','#78c7c8')
        path(f'M-10 5h{w+20}v6h-{w+20}zM-8 11v185M-3 11v185M-12 93h{w+24}v7h-{w+24}z')
        for j in range(36):path(f'M-8 {j*5+16}h5')
        parts.append(f'<circle cx="{w/2}" cy="-5" r="3" fill="#ffc87f"/></g>')
    for x in [282,380,526,678,739]:
        parts.append(f'<g transform="translate({x} 0)">')
        path('M0 220V118h38v102M-6 118h50v-7h-50z','#80b9c7','#14394d')
        for j in range(4):path(f'M0 {118+j*26}h38l-38 26h38l-38-26','#5196a7')
        parts.append('</g>')
    for y in [174,186,198]:
        d=f'M100 {y}H418q12 0 12-12V145q0-10 10-10h46q10 0 10 10v{y-150}q0 10 10 10H790'
        path(d,'#80c1cd','none',6)
        path(d,'#1c5266','none',4)
    for x in [125,330,565,714]:
        path(f'M{x} 225v-44h78v44M{x} 181l40-13 38 13','#65adbd','#12394c')
        for j in range(5):path(f'M{x+9+j*13} 191h7v6h-7z','none','#6fbac3' if j%3 else '#e9bb78')
    return ''.join(parts)+'</svg>'
