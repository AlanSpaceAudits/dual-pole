# shared

`claim_panel.js` adds a "Claim and test" panel to a page: the claim as said, with each quote's video clip playable in the panel
(YouTube or Vimeo, from the quoted moment), the reading of the claim, H₁, H₀ and the outcome, and a link to the section of the main document
(Dual-Pole Model: Claims Tested). It opens from its button (in the page's tab bar where there is one) or with `#claim` in the address; Esc closes.

`claims_data.js` holds the panel content. It is generated from the main document's section sources by
`papers/master/scripts/claims_data.py`; do not edit it by hand.

`add_claim_panel.py PAGE.html KEY [TABBAR]` adds the two script tags to a page. The page builders add them themselves.

Pages and keys: `star-finder` (starfinder), `gallery` (gallery), `sdss-stripe82` (sdss), `starid` (hawaii), `flights` (flights), `magnetic-globe` (magnetic), `sky-paths` (skypaths).
