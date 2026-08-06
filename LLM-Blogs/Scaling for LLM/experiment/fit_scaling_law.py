# -*- coding: utf-8 -*-
"""
Scaling Law 实战实验（对应教程第 3 章）
步骤：
1. 用 Chinchilla 论文的"真实"系数生成一个 loss 曲面 + 少量噪声，模拟真实训练实验数据
2. 用 Chinchilla Approach 3 的方法（log 空间 + Huber loss）拟合 L = E + A/N^alpha + B/D^beta
3. 对比拟合参数与真值，计算 compute-optimal 的 N*, D*
4. 画两张图：固定数据量的 loss-模型规模 幂律曲线；IsoFLOP 曲线与最优前沿
"""
import numpy as np
from scipy.optimize import least_squares
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rng = np.random.default_rng(42)

# ---------- 1. 生成合成实验数据 ----------
# 真值取 Chinchilla (Hoffmann et al. 2022) Approach 3 的系数
E_TRUE, A_TRUE, B_TRUE = 1.69, 406.4, 410.7
ALPHA_TRUE, BETA_TRUE = 0.34, 0.28

def true_loss(N, D):
    return E_TRUE + A_TRUE / N**ALPHA_TRUE + B_TRUE / D**BETA_TRUE

# 模拟一组"训练实验"：模型规模与数据量都按对数均匀采样
N = np.exp(rng.uniform(np.log(1e7), np.log(1e10), 200))   # 10M ~ 10B 参数
D = np.exp(rng.uniform(np.log(1e9), np.log(2e11), 200))   # 1B ~ 200B tokens
L_obs = true_loss(N, D) * np.exp(rng.normal(0, 0.01, 200))  # 1% 观测噪声

# ---------- 2. 拟合 L = E + A/N^alpha + B/D^beta ----------
# 参数化: a=log A, b=log B, e=log E，保证系数为正
def residuals(theta):
    a, b, e, alpha, beta = theta
    with np.errstate(all="ignore"):     # 某些起点会溢出，直接罚掉
        L_hat = np.exp(e) + np.exp(a) / N**alpha + np.exp(b) / D**beta
        z = np.log(L_hat / L_obs)       # 在 log 空间拟合
    if not np.all(np.isfinite(z)):
        return np.full(N.shape, 1e6)
    delta = 1e-3                        # Huber 阈值（Chinchilla 用 1e-3）
    return np.where(np.abs(z) <= delta, z**2 / 2, delta * (np.abs(z) - delta / 2))

best = None
for seed in range(200):  # 多起点网格搜索，避免局部最优
    rs = np.random.default_rng(seed)
    theta0 = [rs.uniform(0, 20), rs.uniform(0, 20), rs.uniform(-1, 2),
              rs.uniform(0, 1), rs.uniform(0, 1)]
    sol = least_squares(residuals, theta0, method="lm")
    if best is None or sol.cost < best.cost:
        best = sol

a, b, e, alpha, beta = best.x
A, B, E = np.exp(a), np.exp(b), np.exp(e)

print("========== 拟合结果 vs 真值 ==========")
print(f"E     : fit {E:7.2f}   true {E_TRUE}")
print(f"A     : fit {A:7.1f}   true {A_TRUE}")
print(f"B     : fit {B:7.1f}   true {B_TRUE}")
print(f"alpha : fit {alpha:7.3f}   true {ALPHA_TRUE}")
print(f"beta  : fit {beta:7.3f}   true {BETA_TRUE}")

# ---------- 3. compute-optimal 分配 ----------
# 给定计算量 C = 6ND，最优分配为幂律：N* ∝ C^a_exp, D* ∝ C^b_exp
a_exp = beta / (alpha + beta)
b_exp = alpha / (alpha + beta)
print("\n========== compute-optimal 指数 ==========")
print(f"N* ∝ C^{a_exp:.3f}   (Chinchilla 论文: ~0.46)")
print(f"D* ∝ C^{b_exp:.3f}   (Chinchilla 论文: ~0.54)")
# 最优 token/参数比（在 alpha=0.34, beta=0.28 附近约 20 tokens/param）
print(f"隐含的 D*/N* ≈ {20 * (beta/alpha) / (0.28/0.34):.0f} tokens/param 量级")

# ---------- 4. IsoFLOP 模拟：给定预算扫描 N，找最优 ----------
print("\n========== IsoFLOP 模拟（固定 C=6ND，扫 N 找最小 loss） ==========")
budgets = [1e18, 1e19, 1e20, 1e21, 1e22, 1e23]
isoflop_curves = []
opt_points = []
for C in budgets:
    Ns = np.logspace(7, 11, 300)
    Ds = C / (6 * Ns)
    Ls = true_loss(Ns, Ds) * np.exp(rng.normal(0, 0.005, Ns.size))
    i = np.argmin(Ls)
    isoflop_curves.append((Ns, Ls))
    opt_points.append((Ns[i], Ds[i], Ls[i]))
    print(f"C={C:.0e}: N*={Ns[i]:.2e}  D*={Ds[i]:.2e}  D*/N*={Ds[i]/Ns[i]:.0f} tok/param  L*={Ls[i]:.3f}")

# ---------- 5. 画图 ----------
plt.rcParams.update({
    "font.family": "serif", "font.size": 10,
    "axes.edgecolor": "#000", "axes.linewidth": 0.8,
    "text.color": "#111", "axes.labelcolor": "#111",
    "xtick.color": "#333", "ytick.color": "#333",
})

# 图1：固定 D，loss vs N 在 log-log 下近似直线（幂律）
fig, ax = plt.subplots(figsize=(6.2, 3.6), dpi=100)
Ns = np.logspace(7, 11, 200)
for Dfix, style in [(1e9, "-"), (1e10, "--"), (1e11, ":")]:
    Ls = true_loss(Ns, Dfix)
    ax.plot(Ns, Ls, style, color="#000", lw=1.2,
            label=f"D = {Dfix:.0e} tokens")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("model size N (parameters)")
ax.set_ylabel("test loss L")
ax.legend(frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig("../assets/fig1-powerlaw.svg")
plt.close(fig)

# 图2：IsoFLOP 曲线 + compute-optimal 前沿
fig, ax = plt.subplots(figsize=(6.2, 3.9), dpi=100)
for (Ns_c, Ls_c), C in zip(isoflop_curves, budgets):
    ax.plot(Ns_c, Ls_c, color="#999", lw=0.9)
    i = np.argmin(Ls_c)
    ax.plot(Ns_c[i], Ls_c[i], "o", color="#000", ms=4)
opts = np.array([(p[0], p[2]) for p in opt_points])
ax.plot(opts[:, 0], opts[:, 1], color="#000", lw=1.6, label="compute-optimal frontier")
for (n_opt, d_opt, l_opt), C in zip(opt_points, budgets):
    ax.annotate(f"C={C:.0e}", (n_opt, l_opt), textcoords="offset points",
                xytext=(6, 5), fontsize=7.5, color="#444")
ax.set_xscale("log")
ax.set_xlabel("model size N (parameters)")
ax.set_ylabel("test loss L")
ax.legend(frameon=False, fontsize=8.5)
fig.tight_layout()
fig.savefig("../assets/fig2-isoflop.svg")
plt.close(fig)

print("\nfigures saved: assets/fig1-powerlaw.svg, assets/fig2-isoflop.svg")
