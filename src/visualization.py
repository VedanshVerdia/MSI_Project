"""Generate the validation illustrations from observations, with no interpolation across gaps."""
import numpy as np
from scipy.stats import chi2, norm
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .diagnostics import correlations

BLUE, ORANGE, TEAL, INK = "#1859B7", "#C35310", "#0A7669", "#122943"


def save(fig, path):
    for suffix in (".pdf", ".png"):
        fig.savefig(str(path) + suffix, dpi=220, bbox_inches="tight", pad_inches=.06)
    plt.close(fig)


def time_curve(ax, df, key, label, color, ls="-"):
    x = df.index.hour.to_numpy() + df.index.minute.to_numpy()/60
    gaps = np.where(np.diff(x) > .09)[0]+1
    ax.plot(np.insert(x, gaps, np.nan), np.insert(df[key].values, gaps, np.nan),
            label=label, color=color, ls=ls, lw=1.65)


def ellipse(ax, center, cov, xlabel, ylabel, confidence):
    s, v = np.linalg.eigh(cov)
    phase = np.linspace(0, 2*np.pi, 251)
    grid = np.stack((np.cos(phase), np.sin(phase)))
    x, y = center[:, None] + (v*np.sqrt(s*chi2.ppf(confidence, 2))) @ grid
    ax.fill(x, y, color="#DCEBFA")
    ax.plot(x, y, lw=1.6, color=BLUE)
    ax.scatter(*center, s=35, zorder=5, color=ORANGE)
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.locator_params(nbins=4)


def make_figures(data, valid, scores, params, info, folder, level):
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10.2,
                         "axes.spines.top":False, "axes.spines.right":False,
                         "axes.edgecolor":"#9AABBA", "axes.labelcolor":INK,
                         "text.color":INK, "axes.grid":True, "axes.axisbelow":True,
                         "grid.color":"#DFE6EF", "grid.linewidth":.6, "legend.frameon":False,
                         "xtick.color":INK, "ytick.color":INK, "pdf.fonttype":42})
    fig, ax = plt.subplots(figsize=(5.2, 2.85), layout="constrained")
    for day, color, label in [("2018-08-15", ORANGE, "15 Aug 2018"), ("2019-02-15", BLUE, "15 Feb 2019")]:
        sel = data[data.index.strftime("%Y-%m-%d") == day]
        if len(sel):
            time_curve(ax, sel, "Pm", label, color)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.21), ncol=2)
    ax.set(xlabel="Source time in h", ylabel="Power in W", ylim=(0, 320))
    save(fig, folder/"seasonal")
    c, _ = correlations(valid, valid.M3_res_W)
    day = "2019-05-15" if "2019-05" in valid.month.values else valid.index[0].strftime("%Y-%m-%d")
    sel = valid[valid.index.strftime("%Y-%m-%d")==day]
    if len(sel) < 3:
        sel = valid[valid.index.normalize() == valid.index.normalize().value_counts().idxmax()]
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.4,2.52), layout="constrained",
                              gridspec_kw={"width_ratios":[1.45, 1]})
    time_curve(a, sel, "Pm", "Measured", BLUE)
    time_curve(a, sel, "M3_W", "M3", ORANGE, "--")
    a.set(ylabel="Power in W", xlabel="Source time in h", ylim=(0, 310))
    a.legend(loc="lower center", ncol=2, fontsize=9, handlelength=1.8, columnspacing=1.1)
    def acf(ax):
        ax.axhline(0, c=INK, lw=.75)
        ax.bar(c.lag_min, c.acf, width=3.0, color=TEAL)
        ax.set(xlabel="Lag in min", ylabel="Residual autocorrelation", xticks=[5,15,30,45,60])
    acf(b)
    save(fig, folder/"validation")
    fig, ax = plt.subplots(figsize=(4.5,2.5), layout="constrained")
    acf(ax)
    save(fig, folder/"acf")
    fig, ax = plt.subplots(figsize=(5.2,2.65), layout="constrained")
    values = scores.loc[["M1","M2","M3","Joint"],"rmse_W"]
    bars = ax.barh(["M1","M2","M3","Joint"],values,color=["#8DA4BE",BLUE,TEAL,"#48647E"],height=.58)
    ax.invert_yaxis()
    ax.set(xlim=(0,24), xlabel="Power RMSE in W", xticks=[0,5,10,15,20])
    ax.bar_label(bars, fmt="%.2f", padding=5, fontsize=11)
    save(fig, folder/"errors")
    electrical_scale = np.diag([1.,100.])
    pairs = [("electrical", electrical_scale@params["M2"],
              electrical_scale@info["M2"]["cov"]@electrical_scale,
              "Reference power in W", r"$\delta$ in %/°C")]
    if len(info["Thermal"]["se"]) == 2:
        pairs.append(("thermal", params["M3"][2:], info["Thermal"]["cov"],
                      "U₀ in W/(m² K)", "U₁ in W s/(m³ K)"))
    for name, center, cov, xlab, ylab in pairs:
        fig, ax = plt.subplots(figsize=(4.0,2.9),layout="constrained")
        ellipse(ax, center, cov, xlab, ylab, level)
        save(fig, folder/(name+"_ellipse"))
    fig, axes = plt.subplots(3, 2, figsize=(10.5,9),layout="constrained")
    r = valid.M3_res_W
    ax = axes[0,0]
    ax.scatter(valid.index, r, color=BLUE, alpha=.28,s=3,rasterized=True)
    ax.set_xticks([x.index[0] for _,x in valid.groupby("month")],
                  [x.index[0].strftime("%b %Y") for _,x in valid.groupby("month")])
    ax.set(ylabel="Power residual in W", xlabel="Source date")
    for ax, key, label in [(axes[0,1],"Gpoa","Irradiance in W/m²"), (axes[1,0],"Tbom","Module temperature in °C")]:
        ax.scatter(valid[key],r,color=BLUE,s=3,alpha=.27,rasterized=True)
        ax.set(xlabel=label, ylabel="Power residual in W")
        ax.axhline(0,c=INK,lw=.6)
    ax = axes[1,1]
    ax.hist(r,bins=100,density=True,color=BLUE,label="Observed")
    x = np.linspace(r.min(),r.max(),500)
    ax.plot(x,norm.pdf(x,r.mean(),r.std(ddof=0)),color=ORANGE,label="Gaussian fit")
    ax.set(xlabel="Power residual in W",ylabel="Density in 1/W")
    ax.legend()
    acf(axes[2,0])
    ax = axes[2,1]
    for key,label in [("Gpoa","Irradiance"),("AIR_TEMP","Air"),("WIND_SPEED","Wind")]:
        ax.plot(c.lag_min,c[key],marker=".",label=label)
    ax.set(xlabel="Input lag in min",ylabel="Cross-correlation")
    ax.legend(ncol=3,fontsize=8)
    save(fig,folder/"diagnostics")
    tr = data[data.split=="training"]
    fig, ax = plt.subplots(figsize=(6,3),layout="constrained")
    ax.scatter(tr.Gpoa,tr.M2_res_W,color=BLUE,s=3,alpha=.28,rasterized=True)
    ax.axhline(0,c=INK,lw=.6)
    ax.set(xlabel="Irradiance in W/m²",ylabel="M2 training residual in W")
    save(fig,folder/"variance_check")
