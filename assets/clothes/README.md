`rail.bin` holds the twelve garments on the clothes rail: cut from flat patterns, draped with Blender's
cloth simulation, then finished with bands, pockets, stitching and buttons. `shoes.bin` and the pictures
beside it are the three pairs on the shelf (colour, `-n` relief, `-m` shine). To rebuild, with `pip install bpy pillow`:

    cd dev/clothes
    python drape.py <name> <folder>     # once for each name in pieces.py
    python dress.py <folder> ../../assets/clothes/rail.bin
    python shoes.py ../../assets/clothes

`dev/shoes.html` shows the shoes on their own.
