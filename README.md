# 固件不兼容响应时滞仿真器

## 产品意图

面向医院信息科，用 SimPy 离散事件仿真量化固件不兼容场景下的 MTTR（平均修复时间）分布，供信息科向院长申请预算增配人力。

## 目标岗位

- 信息科（运维工程师/科长）
- 院长/分管副院长（预算审批）

## 触发场景

月度安全会议 / 收到设备商固件更新公告后，输入 SLA 参数，输出 MTTR 热力图。

## 核心差异化

- **SimPy 四阶段 DAG**：RELEASED → COMPAT_ASSESS → DRIVER_ADAPT → LIVE
- **排队论 M/M/c 模型**：信息科工程师资源分配

## 安装 → 配置 → 使用 → 验收闭环

### 安装

```bash
pip install -r requirements.txt
```

### 配置

编辑 `config.yaml`：

```yaml
n_servers: 2
sla_days: 5
arrival_rate: 0.3
service_rate: 0.2
```

或使用 `.env.example` 复制为 `.env` 后配置环境变量。

### 使用

```bash
# 单次仿真
python -m firmware_mttr_simulator.cli simulate --config config.yaml --events data/sample_events.json --runs 10

# 批量仿真
python -m firmware_mttr_simulator.cli simulate --config config.yaml --events data/sample_events.json --runs 100 --output results/

# 列出可用场景
python -m firmware_mttr_simulator.cli list-scenarios --config config.yaml

# API 服务
python -m firmware_mttr_simulator.api
```

### 验收

运行后检查 `results/<run_id>_summary.json` 和 `results/<run_id>_heatmap.html`：
- MTTR P50 / P90 / P99 数值存在
- 热力图 HTML 可在浏览器打开
- 穿透率（penetration_rate）可计算

## 技术栈

- Python 3.11 + SimPy（离散事件仿真）
- Plotly（热力图可视化）
- FastAPI（REST API，可选）
- Click（CLI）

## 项目结构

```
firmware-mttr-simulator/
├── src/firmware_mttr_simulator/
│   ├── config/     # YAML 加载器
│   ├── data/       # 事件生成器
│   ├── engine/     # SimPy 仿真引擎 + M/M/c 排队论
│   ├── output/     # 报告生成 + 热力图
│   ├── cli/        # Click 命令行
│   └── api/        # FastAPI 端点
├── tests/
│   ├── unit/
│   └── integration/
├── data/           # 合成样本数据
├── results/        # 仿真输出
├── config.yaml
├── requirements.txt
└── README.md
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |