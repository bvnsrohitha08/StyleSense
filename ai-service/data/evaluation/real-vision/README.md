# Real vision photo set

This small set exercises the Qwen image-to-text path with five real photographs. It contains only source files whose Wikimedia Commons file pages identify the image as CC0 1.0. Per-image page, author, date, license, and SHA-256 metadata are in `../real_vision_cases.json`. The local files are 1280-pixel Commons thumbnails with no additional edits.

The benchmark is deliberately small and is not a representative sample of users, cameras, environments, or clothing categories. Its labels cover visible garment category and broad color only. The rack photo has representative labels rather than an exhaustive object count. The label notes and visual evidence were reviewed once during assembly; a second project review is recommended before using model results as a product-quality claim.

No photos of people are included. The dress is displayed on a mannequin. Do not use these cases to infer or score identity, age, gender, body shape, measurements, health, ethnicity, or other personal attributes. Do not treat a one-pass label match as model accuracy.

Run the set from `ai-service/` after configuring `GROQ_API_KEY` in the local `.env`:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_live_evaluations --vision-set real
```

The runner sends each image to the configured Groq vision model and writes a local report under `data/evaluation/results/`. The report is ignored by Git; inspect it manually. Live results depend on the configured model/provider and are not included in this change.

## Image source record

| Local file | Commons source | Author | License |
| --- | --- | --- | --- |
| `white-tshirt.jpg` | [White-tshirt.jpg](https://commons.wikimedia.org/wiki/File:White-tshirt.jpg) | Paulinaela | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `colorful-tshirts.jpg` | [Tshirt.jpg](https://commons.wikimedia.org/wiki/File:Tshirt.jpg) | Kai Pilger | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `cargo-pants.jpg` | [Cargo pants 001.jpg](https://commons.wikimedia.org/wiki/File:Cargo_pants_001.jpg) | Ocdp | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `museum-dress.jpg` | [Dress, details unknown](https://commons.wikimedia.org/wiki/File:Dress,_details_unknown_-_Mus%C3%A9e_de_la_mode_-_Montreal,_Canada_-_DSC07252.jpg) | Daderot | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `worn-shoe.png` | [Worn Shoe.png](https://commons.wikimedia.org/wiki/File:Worn_Shoe.png) | Aupajo | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

CC0 does not establish a model release for identifiable people; this set excludes photos of people for that reason. The Commons file pages remain the authoritative source for current provenance and licensing details.
