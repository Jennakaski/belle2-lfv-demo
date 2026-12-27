# Synthetic demo of the statistical inference pipeline from our IFJ PAN Belle II summer project (2026).
# No real Belle II data, ROOT files or internal server paths are used here.
# Instead of loading ROOT files with uproot and running TabPFN on them, we generate
# fake probability scores (Beta distributions)

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde, norm
from scipy.optimize import minimize
from scipy.integrate import cumulative_trapezoid

# Fix the random seed so running this script gives the exact same numbers
np.random.seed(42) # Every run will produce the exact same numbers and plot

# In the real analysis, we trained TabPFN on 6 kinematic variables:
# ["m_ROE", "nLepton", "p_ltag", "deltaE_Btag", "best_sum", "nPhotonsSelected"]
# and got a probability score P(is signal) between 0 and 1 for every event.
# Here we just fake those scores with Beta distributions:
#   - signal scores lean closer to 1
#   - background scores lean closer to 0
signal_scores_pool = np.random.beta(a=2.2, b=1.1, size=2000)
bkg_scores_pool = np.random.beta(a=1.2, b=3.0, size=5000)

# Create a fine grid from 0 to 1 where we will evaluate our smooth curves
x_grid = np.linspace(0, 1, 5000)

# Turn the noisy histograms into smooth probability density functions (PDFs)
# using Kernel Density Estimation (KDE). bw_method controls how smooth they are.
kde_sig = gaussian_kde(signal_scores_pool, bw_method=0.15)
kde_bkg = gaussian_kde(bkg_scores_pool, bw_method=0.15)

# Evaluate both KDE curves on our fine grid
pdf_sig_eval = kde_sig(x_grid)
pdf_bkg_eval = kde_bkg(x_grid)

# Normalize both curves so that the total area under each one is exactly 1
integrate_numeric = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
pdf_sig_eval /= integrate_numeric(pdf_sig_eval, x_grid)
pdf_bkg_eval /= integrate_numeric(pdf_bkg_eval, x_grid)


def extended_nll(params, data_scores):
    # params contains our two unknowns: number of signal events (n_s) and background events (n_b)
    n_s, n_b = params

    # Background yield cannot be negative
    if n_b < 0:
        return 1e10

    # Look up the signal and background PDF height for each event in our dataset
    p_s = np.interp(data_scores, x_grid, pdf_sig_eval)
    p_b = np.interp(data_scores, x_grid, pdf_bkg_eval)

    # Combine signal and background shapes (we allow n_s to go slightly negative to avoid fit bias)
    p_total = (n_s * p_s) + (n_b * p_b)

    # Protect against log(0) or log(negative) if the combined density dips too low
    if np.any(p_total <= 0):
        return 1e10

    # Standard extended maximum likelihood formula (negative, because scipy minimizes)
    return (n_s + n_b) - np.sum(np.log(p_total))


def profile_nll(n_s_val, data_scores):
    # Fix the signal yield (n_s_val) and find the best background yield (n_b) for that value
    res = minimize(
        lambda n_b: extended_nll([n_s_val, n_b], data_scores),
        [100.0],            # starting guess for background events
        bounds=[(0, None)], # background must be >= 0
        method="L-BFGS-B",
    )
    return res.fun if res.success else 1e10



# We test if our fit can correctly recover different injected signal amounts
signal_injection_tests = [50, 30, 20, 0]
n_bkg_fixed = 100   # expected average number of background events per pseudo-experiment
num_toys = 1000     # number of pseudo-experiments per signal level (can be lowered for faster check)

# We'll save the very first S=0 pseudo-experiment to make a likelihood scan plot at the end
likelihood_scan_dataset = None

print(f"Running Toy MC sweep ({num_toys} toys per injected signal value)...")
for injected_signal in signal_injection_tests:
    fitted_signal_yields = []

    for _ in range(num_toys):
        # Randomly fluctuate the number of signal and background events (Poisson statistics-> the number we observe doesn't stay fixed at theorethical average)
        toy_sig_count = np.random.poisson(injected_signal)
        toy_bkg_count = np.random.poisson(n_bkg_fixed)

        # Draw that many fake scores from our signal and background pools
        toy_sig = np.random.choice(signal_scores_pool, size=toy_sig_count, replace=True) if toy_sig_count > 0 else np.array([])
        toy_bkg = np.random.choice(bkg_scores_pool, size=toy_bkg_count, replace=True) if toy_bkg_count > 0 else np.array([])

        # Merge them into one pretend dataset
        toy_data = np.concatenate([toy_sig, toy_bkg])

        if len(toy_data) == 0:
            fitted_signal_yields.append(0.0)
            continue

        # Save one background-only (S=0) dataset for the single-experiment scan below
        if injected_signal == 0 and likelihood_scan_dataset is None:
            likelihood_scan_dataset = toy_data

        # Fit the pretend dataset to find the best (n_s, n_b)
        res = minimize(
            extended_nll,
            [10.0, float(n_bkg_fixed)], # starting guess: [n_s, n_b]
            args=(toy_data,),
            bounds=[(-100, None), (0, None)],
            method="L-BFGS-B",
        )

        # Save the fitted signal yield (n_s) from this toy
        fitted_signal_yields.append(res.x[0] if res.success else 0.0)

    # Convert list to numpy array and fit a Gaussian to the distribution of fitted signal yields
    fitted_signal_yields = np.array(fitted_signal_yields)
    mu_fit, sigma_fit = norm.fit(fitted_signal_yields)

    # Bias tells us if the fit systematically over- or under-estimates the true signal
    bias = mu_fit - injected_signal

    # Quick one-sided 90% CL upper limit estimate from the Gaussian fit
    upper_limit_90 = max(0.0, mu_fit + 1.645 * sigma_fit)

    print(
        f"  Injected S={injected_signal:2d} | mean={mu_fit:6.2f} | "
        f"bias={bias:6.2f} | sigma={sigma_fit:5.2f} | 90% CL UL={upper_limit_90:5.2f}"
    )



if likelihood_scan_dataset is not None:
    print("\nRunning Profile Likelihood scan for one representative S=0 toy")

    # Test 100 possible signal values between -10 and 40
    signal_scan_range = np.linspace(-10, 40, 100)

    # Compute the profile NLL at every signal value in that range
    nll_vals = np.array([profile_nll(s_val, likelihood_scan_dataset) for s_val in signal_scan_range])

    # Shift the minimum NLL to 0 and turn it back into a relative likelihood curve: L = exp(-Delta NLL)
    likelihood_vals = np.exp(-(nll_vals - np.min(nll_vals)))

    # Integrate the area under the likelihood curve from left to right
    cumulative_area = cumulative_trapezoid(likelihood_vals, signal_scan_range, initial=0)
    norm_cum_area = cumulative_area / cumulative_area[-1] # scale so total area = 1

    # Find the exact signal yield where 90% of the total area is enclosed
    ul_90_scan = np.interp(0.90, norm_cum_area, signal_scan_range)

    print(f"90% CL upper limit : {ul_90_scan:.2f} events")

    # Plot and save the likelihood scan curve
    plt.figure(figsize=(7, 5))
    plt.plot(signal_scan_range, likelihood_vals, color="darkblue", lw=2.5, label=r"Likelihood $L(N_{\mathrm{sig}})$")

    # Shade the region covering 90% of the probability
    plt.fill_between(
        signal_scan_range, 0, likelihood_vals,
        where=(signal_scan_range <= ul_90_scan),
        color="tab:blue", alpha=0.3, label="Enclosed 90% Area"
    )

    # Draw a vertical line marking the 90% CL upper limit
    plt.axvline(ul_90_scan, color="green", linestyle="-.", lw=2, label=f"90% UL: {ul_90_scan:.2f}")

    plt.title("Profile likelihood scan (Synthetic S=0 Toy)")
    plt.xlabel(r"Hypothesized signal yield ($N_{\mathrm{signal}}$)")
    plt.ylabel("Relative likelihood")
    plt.legend(loc="upper right", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig("demo_likelihood_scan.png", dpi=150)
    print("Saved demo_likelihood_scan.png")


