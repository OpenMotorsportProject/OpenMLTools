# Search beyond the query words

Two relevant titles contain neither *human* nor *computer*. Can a search for “human computer interaction” still find them? A 1989 patent provides an unusually small test of this idea, with just nine titles and twelve indexed terms.

Run the [Python study](search.py) offline from the repository root with Python 3.10 or newer. The first line always checks the reference case. The remaining output uses your settings.

```sh
python3 -B applied/search.py
python3 -B applied/search.py --rank 3
python3 -B applied/search.py --rank 2 --threshold 0.91
```

The patent groups five titles on human–computer interaction (c1–c5) and four on graph theory (m1–m4). It deliberately chose these titles for the demonstration. The word *interaction* falls outside the index. The keyword baseline accepts either indexed query word. The SVD rule accepts a title when its **unrounded cosine exceeds 0.90**.

| Rule | Relevant titles returned | Unrelated titles returned |
|---|---|---|
| Keyword | c1, c2, c4 | None |
| Rank 1 | All five | All four |
| Rank 2 | All five | None |
| Rank 3 | c1, c3, c4 | None |

At rank 2, **c5 scores 0.907559**. Raising the cutoff to 0.91 drops it. Increasing rank to 3 reduces matrix reconstruction error but loses two relevant titles at the original cutoff. Approximating a matrix and retrieving documents are different objectives. These results concern one query on the same small collection used to fit the representation. There is no held-out estimate of search quality.

## Reconstruct the calculation

1. Use the raw term counts in Table 2 of [Deerwester et al., US 4,839,853](https://patents.google.com/patent/US4839853A/en). Keep the repeated *system* in c4 and both identical rows for *response* and *time*. The index already incorporates the authors’ choices about words and inflections.
2. Factor the uncentered count matrix as $Y=U S V^T$ by rotating pairs of columns until they are orthogonal. Retain the first $k$ singular directions in descending order. The [two-column regression example](../studies/classical/linear.py) uses a related rotation. This study fits all nine directions.
3. For a query vector $q$ with ones at *human* and *computer*, equation 5 gives $q^T U_k S_k^{-1}$. For document comparisons, equation 4 scales both sides by $S_k$. The query becomes $q^T U_k$ and the documents are rows of $V_k S_k$. Take their cosines, treating magnitudes below $10^{-12}$ as zero. The command accepts ranks 1–9 and finite thresholds from 0 to 1 inclusive. Equality excludes a title.

**Why the diagram matters.** The patent describes Figure 1 as a simplified unscaled plot. The last score column tests one literal reading of it, summing the two rows of $U_k$ and comparing with rows of $V_k$. That gives c5 only 0.870078 at rank 2. The scaled comparison above recovers the reported five matches. This is an interpretation of the equations, with no claim to have recovered the original software.

## Checks and provenance

The test reconstructs all 108 counts and checks both orthonormal bases to absolute tolerance $10^{-12}$. Eight singular values agree with [Table 5](https://patentimages.storage.googleapis.com/7e/32/86/61ff89667a8ad1/US4839853.pdf#page=6) to half a unit in the final printed place. The seventh is 0.845903, which rounds to 0.85. The table prints 0.84. The test allows 0.006 for this entry after observing the discrepancy. It also checks rank 1 and 3 controls, the full-rank keyword overlap at cutoff zero, strict thresholding and invalid inputs. At every rank, raising the threshold from 0 to 1 in steps of 0.01 must never add a title.

The fixture in [search.py](search.py) stores the Table 2 frequencies in patent order. SHA-256 of the 108 unsigned count bytes in row order is `3413a98b6d0d373c67f1bc72856f0641baab7905ed64744ec04d0521533ab9d3`. No title text, scans, lecture material or external code are bundled. Sources accessed 15 December 2026.

- [Gallier and Quaintance, Penn manuscript and terms](https://www.cis.upenn.edu/~jean/gbooks/geomath.html), §23.3, p. 783 in the 16 November 2026 edition, and [Steve Brunton’s UW lecture](https://www.youtube.com/watch?v=xy3QyyhiuY4) explain low-rank approximation.
- [Deerwester et al. (1990), *Indexing by Latent Semantic Analysis*](https://web.stanford.edu/class/linguist289/lsi.pdf) presents the retrieval method. The numerical source here is the patent.
- For an independent implementation, [scikit-learn’s TruncatedSVD](https://scikit-learn.org/stable/modules/generated/sklearn.decomposition.TruncatedSVD.html) accepts documents as rows. Use the transposed counts and the same query, without centering or IDF weighting. This optional [BSD-licensed software](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) is outside the test suite.

The project’s [MIT license](../LICENSE) covers original contributions. Google Patents lists this US grant as expired. [USPTO guidance](https://www.uspto.gov/patents/basics/manage) explains the limits of that status. External works retain their own terms. This educational study has not been peer reviewed.
