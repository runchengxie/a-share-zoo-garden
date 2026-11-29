# 开发指南

[English](development.md) · [项目介绍](../README.zh-CN.md)

[GitHub Pages 在线预览](https://runchengxie.github.io/a-share-zoo-garden/) · [Cloudflare Pages 在线预览](https://a-share-zoo-garden.pages.dev/)

把 A 股简称里含动物词或植物词的股票收编成主题组合，按固定规则每日更新，并与沪深300对比。动物园与植物园分别维护严格、扩展两层候选组合。

两套指数和沪深300 ETF 基准统一从 2021 年 1 月 4 日收盘净值 1 开始，首日建仓，下一交易日起计算收益。早于已知词表版本的历史区间属于事后规则回放。

> 本项目仅供娱乐与研究，不构成任何投资建议。

运行环境需要 Python 3.11.5 或更高版本。

## 它能做什么

- 严格动物园 / 扩展动物园双指数，与沪深300对照
- 第一版植物园规则：只启用明确的多字植物词，暂不纳入容易误匹配的单字词
- 规则词表 + 强制名单，结果可复现
- 每日生成净值、徽章与网页，可选生成 PNG 曲线图
- 可选生成含换手、交易成本的可交易回测诊断
- 可选运行名称审计，发现规则漏收与疑似误收
- 网页按研究报告式信息层级展示指数快照、净值、调仓、成分与方法

## 快速开始

### 1. 安装依赖

需要 [uv](https://docs.astral.sh/uv/)。

`zoo-index` 默认不生成 PNG。添加 `--chart` 可生成 `data/chart.png`，也可用 `zoo-chart` 重绘已有净值文件。

只有 PNG 渲染需要 Noto Sans CJK 或 Source Han Sans CN。Debian/Ubuntu 用户应先安装 `fonts-noto-cjk`，再启动 Python。CI 为绘图测试安装字体，每日计算仅在手动开启 `chart` 选项时安装。

不生成时保留已有 PNG 文件，因此旧图片可能过时。`missing` 回填没有缺失日期时，即使指定 `--chart` 也会跳过输出生成，重绘已有净值请用 `zoo-chart`。净值、公开 JSON、徽章和网页交互图表不受影响。

```bash
uv sync
```

### 2. 配置 Tushare Token

```bash
export TUSHARE_TOKEN=你的token
```

主 Token 偶发限流或失败时，可再设一个备用 Token 走转发代理，由程序自动回退（机制见 [docs/architecture.zh-CN.md](architecture.zh-CN.md#数据源与-token)）：

```bash
export TUSHARE_TOKEN_2=转发代理给你的key
export TUSHARE_API_URL=https://<转发代理地址>
```

### 3. 跑一次

```bash
uv run zoo-index
```

不指定日期时，默认使用上海时区下最近一个完整交易日（当天数据未就绪会回退到上一交易日）。图像与网页数据由脚本生成，初次运行后才会显示。

### 4. 看结果（本地预览网页）

Vite 8 工具链要求 Node.js 20.19 及以上或 22.12 及以上，也支持符合要求的更新版本。CI 和部署使用 Node.js 22。前端使用 React 18、React Router 7 的声明式 `HashRouter` 和 ECharts 6 的 v5 兼容主题。前端升级不会重新计算已发布快照。

完整前端检查应使用 Node.js 22.18 及以上的 22.x 版本，或 24 及以上版本。Node 测试直接导入 TypeScript，所需的内置执行支持在 [Node.js 22.18](https://nodejs.org/en/blog/release/v22.18.0) 默认启用。

```bash
cd web
npm ci
npm run dev
```

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `uv run zoo-index` | 更新最近一个交易日 |
| `uv run zoo-index --backfill` | 回填最近 5 年历史 |
| `uv run zoo-index --start-date 20210104 --backfill-mode all` | 从共同起点全量重算，首日收盘净值为 1 |
| `uv run zoo-chart` | 仅重绘图表，不调用 Tushare |
| `uv run zoo-audit --date YYYYMMDD` | 生成确定性收录审核候选 |
| `uv run zoo-index --backfill-years 5` | 按指定年数回填历史 |
| `uv run zoo-index --output-dir /path/to/output --date YYYYMMDD` | 指定输出目录和交易日 |

更多命令行参数（回填天数、缓存、基准切换、快照等）见 [docs/architecture.zh-CN.md](architecture.zh-CN.md#使用细节)。

名称审计默认只生成本地 `artifacts/audit/` 报告，不修改规则和指数成分。配置 `GEMINI_API_KEY` 或 `OPENROUTER_API_KEY` 后，可追加 `--llm` 进行批量语义复核，LLM 失败不会影响 `zoo-index`。

植物园当前使用独立的 [configs/plant_rules.yml](../configs/plant_rules.yml) 词表。它与动物园共享匹配、上市状态、ST、流动性和复权收益计算逻辑。主输出结构按动物园、植物园两个主题分别组织，每个主题含严格、扩展两种变体。

理论指数使用 `zoo_strict_ret` 与 `zoo_extended_ret` 等毛收益字段。若在`configs/backtest.yml` 中开启可交易回测，还会额外输出换手、佣金、印花税、滑点和成本后净值字段，默认配置不会改变理论指数。

## 规则、产物与架构

- 收录规则与指数方法：见 [docs/methodology.zh-CN.md](methodology.zh-CN.md)
- 产物结构、数据流、部署与 Token 机制：见 [docs/architecture.zh-CN.md](architecture.zh-CN.md)

## 部署

项目同时部署到 GitHub Pages 和 Cloudflare Pages。`.github/workflows/daily.yml` 在每个交易日收盘后计算数据并部署 GitHub Pages。`.github/workflows/deploy-cloudflare.yml` 在 `main` 更新或每日发布成功后，使用主分支中的 `published/data` 和 `published/plant/data` 构建并部署 Cloudflare Pages。每日数据提交由自动化令牌完成，因此还需监听每日工作流完成事件，保证镜像跟随更新。GitHub Actions 需要配置 `TUSHARE_TOKEN`、`CLOUDFLARE_API_TOKEN` 与 `CLOUDFLARE_ACCOUNT_ID`。细节见 [docs/architecture.zh-CN.md](architecture.zh-CN.md#部署)。

## 开发与测试

Python 计算与数据逻辑：

```bash
uv sync --frozen --extra formal
uv run --extra formal ruff format --check .
uv run --extra formal ruff check .
uv run --extra formal ty check
uv run --extra formal pytest
```

前端视觉契约与生产构建：

```bash
cd web
npm ci
npx playwright install chromium
npm test
npm run test:browser
npm run build
```

`formal` extra 在 Python 3.12 及以上安装固定版本的执行与契约依赖。较旧的受支持 Python 版本会跳过需要 `backtest_runtime` 的测试。`.github/workflows/ci.yml` 执行上述 Python 检查和前端检查。`uv audit --frozen` 报告依赖漏洞，但不阻断 CI。pytest 输出覆盖率，当前没有最低覆盖率门槛。未预期的警告会导致测试失败，有意触发的警告必须明确捕获。

跨仓契约测试失败时，运行 `uv run --extra formal python scripts/diagnose_runtime_dependencies.py`。它会输出实际使用的 Python 可执行文件、包版本、模块路径和已安装的 Git revision，便于与 `pyproject.toml` 和 `uv.lock` 核对。CI 会在 pytest 前输出相同诊断，并明确标记缺失的包或无效的安装元数据。诊断不验证功能，也不能代替契约测试。输出省略了可能包含凭据的来源 URL。

CI 还会构建 sdist，再从 sdist 构建 wheel，在独立环境中安装 wheel 和锁定的基础依赖。随后在源码目录之外，使用 Python `-I` 运行 `tests/acceptance/association_wheel.py`。检查涵盖安装模块来源、三份冻结关联研究输入的原始字节、合成行情采集和安全的供应商失败输出，不请求真实供应商。

wheel 从权威 `published/` 路径读取 `association_registration.json`、样本和协议，将它们复制为包内资源。原始文件保持不变，editable 安装继续读取源码副本。包内不包含当前观察结果、供应商原始数据或凭证。

浏览器回归启动本地 Vite 服务，读取公开快照作为测试数据，并拦截外部请求。它检查中英文及未知语言偏好回退时的窄屏布局，保留证据表格的内部滚动，不验证线上字体或供应商服务。运行前需安装 Chromium；Linux 主机可能需要用 `npx playwright install --with-deps chromium` 安装系统依赖。

网页默认使用 `en-US`，并提供 `zh-CN` 切换。有效的 `?lang=` 参数优先于保存的 `a-share-zoo-locale` 偏好。未知值使用已保存的偏好，或回退到英文。语言只改变同一份公开 JSON 快照的展示。

## Python 版本迁移

Pillow 13 的安全修复要求 Python 3.11，SoupSieve 的安全修复要求 Python 3.11.5。当前最低支持版本为 Python 3.11.5。先运行 `uv python install 3.11`，再运行 `uv sync --python 3.11 --frozen --extra formal` 重建环境。验证目标为 Python 3.11 和 3.13。正式诊断所需的可选 provider 仍要求 Python 3.12 或更高版本，原有版本固定保持不变。业务 API、数据格式和已有结果不变，不需要重新计算数据。

独立的[市场联想观察池](market-associations.zh-CN.md)记录谐音、生肖等有来源的市场叙事。网页提供双语入口，观察记录不改变指数成分。
