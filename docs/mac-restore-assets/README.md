# Mac 恢复附件

记录日期：2026-10-01。主指南为 [Mac 设置与重装恢复指南](../mac-mouse-preferences.md)。此目录属于 agent-config 个人记录，不同步到 anywhere-agents。

这些文件是经过内容筛选的本机快照。没有密码、token、私钥、聊天正文或应用账户数据库，也没有完成空白 Mac 重装演练。不要把参考 JSON 直接覆盖到应用配置路径。

| 文件 | 用途和恢复目标 |
| --- | --- |
| `base-history.yml` | base 的 Conda 直接依赖参考；新 Miniforge 已经有 base，不要重复创建同名环境 |
| `py312-history.yml` | py312 的 Conda 直接依赖；在尚无该环境时用 mamba env create 创建 |
| `development-inventory.json` | base/py312 的包名、版本、构建标识、channel，以及 6 个 editable 包对应的源 repo；不含包源认证 URL |
| `py312-pip-observed.txt` | Conda 元数据中标为 pypi 的版本，排除 editable 包；需要时在 Conda 依赖之后安装，可能仍有平台或解析冲突 |
| `anywhere-agents.config.yaml` | 用户规则包选择，目标 `~/.config/anywhere-agents/config.yaml`；检查是否需与已有配置合并 |
| `agent-preferences.json` | Codex/Claude/Agy 的少量非密钥设置参考，按目标版本的实际配置结构合并 |
| `desktop-preferences.json` | 鼠标、窗口、字体、输入法、IDE、登录项等参考；含已标出的当前值与偏好差异 |
| `git-global-ignore.txt` | 两条全局 ignore 规则，目标 `~/.config/git/ignore`；已有文件则合并而非覆盖 |
| `cli-auto-update.py` | 原本机更新脚本的副本，目标 `~/.local/share/cli-auto-update/update.py` |
| [prun-check.py](prun-check.py) | 生成合成引文和核对逐条答案。脚本本身不调用模型。 |
| `io.github.yzhao062.cli-auto-update.plist` | 自动更新的 LaunchAgent；安装路径与 Python 解释器先核对再加载 |
| `io.github.yzhao062.vibesignal.plist` | VibeSignal widget 的 LaunchAgent；也可由当前版本 `vibesignal install-autostart` 重建 |

## 快速恢复顺序

1. 安装开发工具、Miniforge、所需桌面应用，完成 GitHub 登录。
2. 恢复 repo 和其未提交工作；私有 `.env`、凭据、数据从独立加密备份取回。
3. 用 `py312-history.yml` 重建 Conda 环境，按项目的 requirements/lockfile 安装 Python 依赖；`py312-pip-observed.txt` 用于补齐旧环境或排查版本。新 base 中原有 9 个 pip 包的名字和版本在 JSON 中，按需要恢复。
4. 按 JSON 的 editable_packages 对应关系安装本地源包。不要把这些包换成 PyPI 同名版本。
5. pipx 显式使用 py312 安装 anywhere-agents、azure-cli、twine、`vibesignal[macos]`；安装 standalone CLI 并检查 PATH。
6. 恢复用户 packs，运行 consumer bootstrap，再合并个人 Agent 偏好、VibeSignal hooks 和 IDE 连接。
7. 应用内部恢复桌面偏好；检查鼠标 app overrides、权限、主题和字体。
8. 最后加载启动项，核对更新日志，按主指南验收并确认外部备份可恢复。

包清单记录观察到的状态，不代表推荐永久锁死所有版本。自动更新会使 CLI 版本继续变化。特别是 Python 3.14 的 base 与 Python 3.12 的项目环境不能混为一个解释器。

## 无提示引文核查

给 Codex 和 Claude 各准备一个全新的临时项目，沿用相同的共享规则和技能。确认个人偏好已加载，检查派发权限与可用额度。以下两条命令都在 `docs/mac-restore-assets/` 运行。把 `PROJECT` 换成临时项目的绝对路径，`REPLY` 换成项目外的回复文件绝对路径。遇到已有的 `sources/` 时脚本停止。

```bash
"$HOME/miniforge3/envs/py312/bin/python" prun-check.py --prepare "PROJECT"
```

在各自项目里开新会话，只发送命令打印的题目。保存最终回复为 UTF-8 文本，每条答案单独一行，格式如 `B01-1 R123 Y`。

```bash
"$HOME/miniforge3/envs/py312/bin/python" prun-check.py --check "REPLY"
```

**准确性。** 退出码为 0 表示 72 行的引文编号、匹配记录和错误类别全部一致。汇总数字另查。2026-12-26 实测两个主代理各答对 72 条。Codex 启动两个 Agy，Claude 用本地脚本复核。

**派发。** 上述题目只有 12 组重复的语义对应，单人可以快速查全。这里仅借用[路由检查](../../skills/prun/references/routing-checks.md)核对原生助手、外部派发状态和实际返回结果，不套用其中十二目录任务的并发预期。满分不能证明自动派发有效。判断漏派还要用需逐篇阅读的材料，检查是否有适合交给助手的工作被遗漏，或主代理本可同时推进其他工作却一直在等。

只有可分配的工作确实遗漏或无谓串行时，才在对应主代理的隔离配置里试改个人偏好。保持两组的权限、模型和工具一致，只把 `Start independent work together.` 换成以下两句，重新核对同一批材料。

> Before working through a substantial batch yourself, decide whether headless workers would finish any checkable part sooner or cover it better. If so, launch those parts together with any useful native help.

再试一个小任务，把同一句话同步到主页、简介和 CV，检查是否过度派发。只有新偏好能补上缺口、保持准确性且成本合理时，再换一项同类任务确认收益。结果不明确就保留原设置。

## 私有备份仍需另做

详细 repo 状态清单在 `~/.local/state/mac-recovery/2026-10-01/`，不在本目录。SSH/云/发布凭据、Overleaf/HPC 配置、Codex automation 定义和本地历史、浏览器/应用账户数据、项目未提交和忽略文件都需要独立备份。复制这份附件目录不能恢复这些内容。

手动归档应用数据前，先保存工作并正常退出相关应用；使用应用支持的同步、导出或系统迁移机制。重新登录和原设备授权可能仍是恢复步骤的一部分。恢复后确认成功，再处理旧备份。
