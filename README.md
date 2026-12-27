# Search for Lepton Flavor Violation in Rare B Decays ($B^+ \to K^+ \tau^- \mu^+$)

This repository shares the main plots and final slides from my summer research project during the IFJ PAN Particle physics summer student programme 2026 (Belle II group, Kraków, Poland).

## What the project was about
* Decay channel: We searched for $`B^+ \to K^+ \tau^- \mu^+`$, a very rare decay that should not happen in the Standard Model ($`\mathcal{B} \sim \mathcal{O}(10^{-50})`$).
* Tagging: We used semileptonic tagging ($`B \to D\ell\nu`$) because it gives about 4–5× more events than hadronic tagging. The downside is the missing neutrinos, so we used geometry ($`\sin\phi`$, $`\cos\theta_{\text{tag}}`$) to constrain their directions.
* Machine learning: We tested TabPFN to separate signal from background using 3 to 6 kinematic variables (`m_ROE`, `nLepton`, `p_ltag`, `deltaE_Btag`, `best_sum`, `nPhotonsSelected`), getting an AUC of 0.8034 with 6 variables.
* Statistics: We turned the classifier outputs into smooth signal and background shapes using KDE, ran a profile negative log-likelihood ($`\Delta\text{NLL}`$) fit and checked our setup with 1000 Toy Monte Carlo pseudo-experiments ($`S = 0, B = 450`$) plus a linearity test.

## Main results
* 90% CL upper limit (events): $`N_{\text{upper}} = 18.45`$ events
* 90% CL branching fraction upper limit:

$$\mathcal{B}(B^+ \to K^+ \tau^- \mu^+) < 6.78 \times 10^{-5}$$

(using $`N_{B\bar{B}} = 772 \times 10^6`$, $`\varepsilon_{\text{MC}} = 0.003259`$, $`\mathcal{B}(\tau \to \pi\nu) = 10.82\%`$)


## Figures
<table>
  <tr>
    <td><img src="roc_comparison.png" alt="ROC comparison" width="380"></td>
    <td><img src="kde_templates.png" alt="KDE templates" width="380"></td>
  </tr>
  <tr>
    <td><img src="toy_mc_ul90.png" alt="Toy MC UL90" width="380"></td>
    <td><img src="linearity_test.jpeg" alt="Linearity test" width="380"></td>
  </tr>
</table>


## Slides
You can find the full presentation from the final symposium on July 31, 2026 (done together with Kamil Medrek) here: [`presentation ifj pan 2026.pdf`](<presentation ifj pan 2026.pdf>).

(Note: There is no real Belle II data or internal collaboration code here. The figures only show the methods and results from our summer project.)
