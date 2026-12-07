# Fashion knowledge source audit

Reviewed 2026-12-07 against linked publisher or agency pages. This is a
provenance and content-scope check for the summaries in `data/knowledge/`; it
is not legal advice or an independent peer review of the underlying research.
The dataset manifests remain the machine-readable source of record.

## External sources

| Source | What the corpus uses | Accuracy and scope check | Reuse basis in the manifest |
| --- | --- | --- | --- |
| [NISTIR 5411, *Body Dimensions for Apparel*](https://www.nist.gov/publications/body-dimensions-apparel) (1994) | Historical reference for defined body measurements and apparel fit. | NIST describes this as a compilation comparing five measurement reports, and notes that the underlying U.S. sizing measurements were old even in 1994. The corpus explicitly says it is not current population sizing data and does not derive an ideal body shape or make image-based body classifications. | U.S. federal government work; the manifest records the U.S. public-domain basis and the statutory exception caveat. |
| [McKinney and Eike, *Creating an Open Educational Resource (OER) on Adaptive Apparel Design: Why and How*](https://www.iastatedigitalpress.com/itaa/article/17208/galley/15541/download/) (2023) | Wearer communication, research, and fitting as part of adaptive apparel design. | The paper describes the design process and fitting with disabled clients. The corpus turns that into wearer-led options and expressly prohibits inferring disability or dressing needs. The source does not validate automated disability or body inference. | The paper states CC BY 4.0; the manifest records its authors, source URL, and license URL. |
| [Gray et al., *The Science of Style: In Fashion, Colors Should Match Only Moderately*](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0102772) (2014) | A narrow finding that moderate coordination scored well for tested color palettes and study participants. | The authors call for testing in naturalistic settings and note fashion varies by culture, time, cut, design, and trend. The corpus presents this as an optional palette experiment, never as a universal style rule. | The publisher page identifies the Creative Commons Attribution License; the manifest records authors, URL, and CC BY 4.0 link. |
| [Perrett and Sprengelmeyer, *Clothing Aesthetics: Consistent Colour Choices to Match Fair and Tanned Skin Tones*](https://journals.sagepub.com/doi/10.1177/20416695211053361) (2021) | A limited study of preferences for simulated clothing colors shown with 12 White women's faces. | The corpus identifies the narrow sample and exploratory result, and does not assign a palette, seasonal color type, or recommendation from a user's image or skin tone. The paper cannot support generalization to other populations or individual preferences. | The article copy identifies CC BY 4.0; the manifest records the authors, DOI, and license URL. |
| [FTC Care Labeling Rule, 16 CFR Part 423](https://www.ftc.gov/legal-library/browse/rules/care-labeling-textile-wearing-apparel-certain-piece-goods-text) | The rule's care-instruction and reasonable-basis requirements for covered U.S. products and parties. | The official rule names manufacturers and importers (including organizations directing or controlling manufacture or import) and requires a reasonable basis for care information. Corpus guidance is U.S.-specific and tells users to follow the actual garment label. | U.S. federal rule text; the manifest records the U.S. public-domain basis and statutory exception caveat. |
| [FTC, *Clothes Captioning: Complying with the Care Labeling Rule*](https://www.ftc.gov/business-guidance/resources/clothes-captioning-complying-care-labeling-rule) | FTC examples of reliable evidence, expertise, testing, and whole-garment support for care instructions. | The FTC says experience and industry expertise may suffice in some cases and testing may be needed in others; components must support care for the garment as a whole. The summary preserves those qualifications and directs legal interpretation to the rule. | U.S. federal agency guidance; the manifest records the U.S. public-domain basis and statutory exception caveat. |

## Attribution and reuse controls

- The manifests include the source title, authors where available, publisher,
  publication date, original URL, license and license URL, access date,
  provenance type, limitations, and review status.
- The indexed records are concise paraphrased summaries or project-authored
  product guidance; source passages, figures, and photos are not copied into
  the corpus.
- Retrieved source objects preserve source metadata for API attribution. Keep
  this metadata with any redistributed corpus or index, and follow the
  applicable license's attribution and change-notice terms.
- The public-domain classification is limited to U.S. copyright treatment of
  qualifying federal works and remains subject to the exceptions recorded in
  the manifests. Do not assume that third-party material embedded in an agency
  page is public domain; none is included in these summaries.
- `source_and_license_reviewed` records this project review. It is not a
  representation that a source is current or that every legal question has
  been resolved. Check a source again before expanding or republishing its
  content.

## Evaluation boundary

The automated retrieval set measures source ranking, not answer truth or
helpfulness. The current report has no human ratings, and its synthetic image
cases are not a real-photo accuracy benchmark. See the README's evaluation
steps and `data/evaluation/human_review_rubric.md` before making quality claims.
