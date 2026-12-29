"""Disegni vettoriali inseriti nelle pagine. I colori li dà static/css/site.css."""

# Aereo visto dall'alto, disegnato con la punta in su: la stessa sagoma serve per il colore e per il contorno.
_AIRPLANE_SHAPE = (
    "M0-54C4.6-50 6.4-41 6.4-31V-13L51 17C53 18.6 53.4 21.5 52.6 25L6.2 11.5 4.6 36 19 46.5"
    "C20 47.5 20.2 49.5 19.7 51.5L0 46.5-19.7 51.5C-20.2 49.5-20 47.5-19 46.5L-4.6 36-6.2 11.5-52.6 25"
    "C-53.4 21.5-53 18.6-51 17L-6.4-13V-31C-6.4-41-4.6-50 0-54Z")

# Il filtro rende irregolari bordi e intensità del colore, come un acquerello.
AIRPLANE = (
    '<svg class="airplane" viewBox="0 0 300 130" aria-hidden="true"><defs>'
    f'<path id="airplane-shape" d="{_AIRPLANE_SHAPE}"/>'
    '<filter id="watercolor" x="-20%" y="-20%" width="140%" height="140%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="3" seed="4" result="noise"/>'
    '<feDisplacementMap in="SourceGraphic" in2="noise" scale="5" result="uneven"/>'
    '<feColorMatrix in="noise" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  1.6 0 0 0 .1" result="density"/>'
    '<feComposite in="uneven" in2="density" operator="in"/></filter></defs>'
    '<path class="trail" d="M8 104C44 122 92 118 112 88 126 66 104 46 90 62 76 80 108 104 150 92 176 85 196 76 214 66"/>'
    '<g transform="translate(246 48) rotate(62) scale(.82)">'
    '<use class="wash" href="#airplane-shape" filter="url(#watercolor)" transform="translate(2 2)"/>'
    '<use class="tint" href="#airplane-shape"/><use class="outline" href="#airplane-shape"/></g></svg>')
