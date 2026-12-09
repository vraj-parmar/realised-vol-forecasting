# 8. Reading list

The papers behind every method in this project, grouped by topic, each with a
one-paragraph summary in my own words of what it says and why it matters here.
These are study summaries, to be revised as I read each paper in full.

---

## 8.1 Textbooks

- **Tsay, R. S. *Analysis of Financial Time Series*.** The standard graduate
  text: returns, ARCH and GARCH, maximum likelihood, and high-frequency data.
  Chapters on conditional heteroskedasticity cover notes 3 and 1.
- **Hull, J. C. *Options, Futures, and Other Derivatives*.** Options, the Greeks,
  Black–Scholes, volatility smiles, VaR and expected shortfall (notes 6 and 7).
- **Gatheral, J. *The Volatility Surface*.** How practitioners model the implied
  volatility surface: stochastic volatility, local volatility and the skew.
- **Sinclair, E. *Volatility Trading*.** A practical view of trading volatility:
  forecasting realised volatility, the variance risk premium, and sizing.

---

## 8.2 Stylised facts and conditional volatility

**Mandelbrot (1963), "The variation of certain speculative prices".** Showed that
price changes have far fatter tails than a normal distribution and that large
changes cluster together. These are two of the stylised facts in note 1, and the
starting point for every volatility model.

**Engle (1982), "Autoregressive conditional heteroscedasticity…".** Introduced
ARCH: the variance of today's shock depends on recent squared shocks, with the
weights estimated from data. It made volatility clustering something a model
could forecast, and earned a Nobel prize.

**Bollerslev (1986), "Generalized autoregressive conditional
heteroskedasticity".** Added yesterday's variance to ARCH, giving GARCH(1,1):
three parameters that capture a long memory of past shocks. Model M4.

**Nelson (1991), "Conditional heteroskedasticity in asset returns: a new
approach".** EGARCH: models the log of variance, so no constraints are needed for
positivity, and lets the sign of a shock matter. The reference point for
asymmetric GARCH models.

**Glosten, Jagannathan and Runkle (1993), "On the relation between the expected
value and the volatility of the nominal excess return on stocks".** Added a term
that switches on after negative shocks, so bad news raises volatility more: the
GJR-GARCH model (M5). In this project it was the hardest model to beat.

**Hansen and Lunde (2005), "A forecast comparison of volatility models: does
anything beat a GARCH(1,1)?".** Compared hundreds of ARCH-type models and found
that GARCH(1,1) is hard to beat for exchange rates, but that models with a
leverage effect do better for stock returns. This project's results line up
with that: GJR-GARCH was competitive with HAR on indices.

---

## 8.3 Realised measures

**Andersen and Bollerslev (1998), "Answering the skeptics: yes, standard
volatility models do provide accurate forecasts".** GARCH forecasts looked poor
when judged against squared daily returns, because that proxy is so noisy. Judged
against realised variance from intraday data, they were good. The origin of using
realised variance as the target (note 2).

**Andersen, Bollerslev, Diebold and Labys (2003), "Modeling and forecasting
realized volatility".** Showed that simple time-series models fitted directly to
realised volatility forecast better than GARCH on daily returns, and documented
the long memory of realised volatility. The main motivation for HAR-type models.

**Barndorff-Nielsen and Shephard (2002, 2004).** Set out the theory of realised
variance (convergence to quadratic variation) and introduced bipower variation,
which separates jumps from continuous variation. The basis of BV and the jump
split in notes 2 and 4.

**Zhang, Mykland and Aït-Sahalia (2005), "A tale of two time scales".** Showed
how microstructure noise biases realised variance at fine grids, and that
subsampling and combining two time scales correct it. Background to the
signature plot and to subsampled RV (D013).

**Hansen and Lunde (2005), "A realized variance for the whole day based on
intermittent high-frequency data".** How to turn a realised variance measured
over the trading session into a measure for the whole day, including the
overnight period. Background to the total-variance target (note 2, section 2.9)
and to its scaled alternative.

**Hansen and Lunde (2006), "Realized variance and market microstructure
noise".** Studied the properties of the noise and its effect on realised
variance in detail. Background to the choice of a 5-minute grid.

**Barndorff-Nielsen, Hansen, Lunde and Shephard (2008), "Designing realized
kernels…".** Realised kernels remove noise by adding weighted products of
returns at several lags. Not used here, but the main alternative to sparse
sampling.

**Barndorff-Nielsen, Kinnebrock and Shephard (2010), "Measuring downside risk:
realised semivariance".** Split realised variance into the parts from negative
and positive returns. The basis of RS⁻ and RS⁺.

**Liu, Patton and Sheppard (2015), "Does anything beat 5-minute RV?".** Compared
hundreds of realised measures across asset classes; plain 5-minute RV was very
hard to beat. Support for the choice in D013.

---

## 8.4 HAR models

**Müller, Dacorogna, Davé, Olsen, Pictet and von Weizsäcker (1997),
"Volatilities of different time resolutions".** The heterogeneous market
hypothesis: traders with different horizons create volatility components at
different frequencies, and long-horizon volatility feeds short-horizon
volatility. The economic story behind HAR.

**Corsi (2009), "A simple approximate long-memory model of realized
volatility".** The HAR-RV model: daily, weekly and monthly averages of realised
variance in one regression, fitted by OLS. Simple, and it reproduces long memory
well. Models M6 and M7.

**Andersen, Bollerslev and Diebold (2007), "Roughing it up: including jump
components…".** Split realised variance into continuous and jump parts in a HAR
model and found the jump part adds little to forecasts. Model M8, and consistent
with M8 being the weakest HAR model here.

**Patton and Sheppard (2015), "Good volatility, bad volatility: signed jumps and
the persistence of volatility".** Found that negative semivariance predicts
future volatility much better than positive semivariance. Model M9, which was
among the best models in the holdout.

---

## 8.5 Forecast evaluation

**Diebold and Mariano (1995), "Comparing predictive accuracy".** A test of
whether two forecasts have equal expected loss, using the long-run variance of
the loss differences. Used for every pairwise comparison.

**Politis and Romano (1994), "The stationary bootstrap".** Resample blocks of
random, geometrically distributed length, so the resampled series stays
stationary and keeps its autocorrelation. Used for the intervals and inside the
MCS.

**Politis and White (2004), "Automatic block-length selection for the dependent
bootstrap".** A data-driven rule for the average block length. Used for every
bootstrap here.

**White (2000), "A reality check for data snooping"; Hansen (2005), "A test for
superior predictive ability".** Tests of whether the best of many models really
beats a benchmark, allowing for the search. Background to pre-registration and
trial counting.

**Patton (2011), "Volatility forecast comparison using imperfect volatility
proxies".** Proved which loss functions rank volatility forecasts correctly when
the proxy is noisy: MSE and QLIKE are robust, many others are not. The reason
for the two losses used here.

**Hansen, Lunde and Nason (2011), "The model confidence set".** Find the set of
models that cannot be told apart from the best, by repeatedly testing equal
accuracy and removing the worst. The third success criterion.

---

## 8.6 Using volatility

**Moreira and Muir (2017), "Volatility-managed portfolios".** Scaling factor
portfolios by inverse recent variance raised their Sharpe ratios. The
motivation for testing forecast value through volatility targeting.

**Cederburg, O'Doherty, Wang and Yan (2020), "On the performance of
volatility-managed portfolios".** Found that, implemented in real time and
compared fairly, most volatility-managed strategies do not reliably beat the
originals. A caution consistent with stage 5's result.

---

## 8.7 Implied volatility and the wider field

**Black and Scholes (1973), "The pricing of options and corporate
liabilities".** The option-pricing formula under constant volatility, which
defines implied volatility.

**Heston (1993), "A closed-form solution for options with stochastic
volatility…".** Mean-reverting stochastic variance correlated with the price,
with a near-closed-form option price. Produces the equity skew.

**Demeterfi, Derman, Kamal and Zou (1999), "More than you ever wanted to know
about volatility swaps".** How variance swaps are priced and replicated with a
$1/K^2$ strip of options. The basis of the VIX formula.

**Carr and Wu (2009), "Variance risk premiums".** Measured the variance risk
premium with synthetic variance swaps across indices and stocks: it is large,
negative for the buyer of variance, and varies over time.

**Bollerslev, Tauchen and Zhou (2009), "Expected stock returns and variance risk
premia".** Implied minus realised variance predicts stock-market returns a few
months ahead. The motivation for the optional VIX extension.

**Gatheral, Jaisson and Rosenbaum (2018), "Volatility is rough".** Log-volatility
behaves like a fractional Brownian motion with a very small Hurst exponent
(about 0.1). Fits realised volatility data and the short-dated skew, and links to
the long memory that HAR approximates.

---

## 8.8 Interview questions

**Q1.** Which paper would you cite for why HAR models forecast well, and what is
the argument?

<details><summary>Answer</summary>

Corsi (2009), building on the heterogeneous market hypothesis of Müller et al.
(1997): traders at daily, weekly and monthly horizons create volatility
components at those frequencies, and a regression on the three averages of
realised variance reproduces long memory with very few parameters.

</details>

**Q2.** Why did Andersen and Bollerslev (1998) say GARCH forecasts had been
judged unfairly?

<details><summary>Answer</summary>

Because they were compared with squared daily returns, an extremely noisy proxy
for the true variance, so even a perfect forecast would explain little of its
variation. Against realised variance from intraday data, the same forecasts
looked accurate.

</details>

**Q3.** What did Patton (2011) show, and why does it matter for this project?

<details><summary>Answer</summary>

That only some loss functions rank volatility forecasts correctly when the
target is a noisy proxy; MSE and QLIKE are robust. Because realised variance is
only a proxy, the project uses those two losses.

</details>

**Q4.** What does Hansen and Lunde's "does anything beat a GARCH(1,1)?" find, and
how does it relate to your results?

<details><summary>Answer</summary>

GARCH(1,1) is hard to beat for exchange rates, but for stock returns models with
a leverage effect do better. Here, the asymmetric GJR-GARCH was as good as the
best HAR model on equity indices, consistent with that finding.

</details>
