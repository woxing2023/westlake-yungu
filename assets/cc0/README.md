# Surface scans and environment

All files listed in [manifest.json](manifest.json) are Poly Haven assets under
[CC0-1.0](https://polyhaven.com/license). Original asset pages, download URLs,
byte sizes and SHA256 digests are retained per file. The source archive includes
these reusable assets; campus photographs in `references/` are separate research
references and are not distributed as textures.

Materials: asphalt_02, leafy_grass, concrete_pavement, concrete_layers_02,
japanese_camphor_bark, tree_small_02 / island_tree_01 leaf atlases, and the
kloofendal_48d_partly_cloudy lighting environment.

These are generic scanned materials selected to resemble the observed campus,
not scans taken at Westlake. The shader tints the lawn to match the green reference
photographs. The leaf atlas is cropped and combined with its alpha mask; branch
geometry is authored by this project. The HDRI supplies lighting and reflection;
its photographed landscape is not inserted as campus scenery.

`python tools/fetch_pbr_assets.py` verifies or restores exactly this snapshot.
