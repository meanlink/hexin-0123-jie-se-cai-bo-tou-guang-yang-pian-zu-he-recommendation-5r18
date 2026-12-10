# 截色 · 彩玻透光样片组合推荐

夜簧修复间在旧彩窗上替换三列样片。金工、采光测量员和装配员按边缘余量、相邻色温与透光范围拟定台架组合。

## 启动

```sh
python3 -m app demo
python3 -m unittest -q
docker compose up --build --wait
```

API 默认监听 `127.0.0.1:19832`。本地 CLI 操作通过 `python3 -m app commands --role operator` 查看。
服务端使用 Python 3.11.2 标准库。SQLite 持久化、HTTP 调用、权限及备份流程见 [运行文档](docs/operating.md)。
演示账号及登录方式见 [角色说明](docs/roles.md)。

## 业务记录

- **玻材样片**。余量按两边崩口扣除，退役样片不可参加试装。。写入 `catalog-pane`，查询 `list-pane`，操作 `pane-trim`, `retire-pane`。
- **台架校灯**。每种灯单独保存校准亮度与色温。跨校准有效日的测试失效。。写入 `register-lamp`，查询 `list-lamp`，操作 `lamp-at-day`, `expire-lamp`。
- **透光读数**。透光率以本次校准亮度为分母，脏读数不进入组合排序。。写入 `log-transmission`，查询 `list-transmission`，操作 `read-transmission`。
- **窗孔约束**。先取铅槽内净宽，再以两个相邻窗格最坏色差约束候选。。写入 `register-opening`，查询 `list-opening`，操作 `measure-cut-budget`。
- **试装配板**。在采样日和校准日相容的前提下，以最坏邻片色差、试装边距排序。。写入 `open-trial-board`，查询 `list-mockup`，操作 `recommend-trial-board`。

## CLI 示例

```sh
python3 -m app seed
python3 -m app call lamp-at-day --role viewer --body '{"record_id": "D65-7", "day": 13}'
python3 -m app call recommend-trial-board --role viewer --body '{"record_id": "B-23"}'
python3 -m app call retire-pane --role admin --body '{"record_id": "G-5", "expected": 1}'
python3 -m app call recommend-trial-board --role viewer --body '{"record_id": "B-23"}'
```

示例记录和验证命令在 `fixtures/`、`tests/`。授权边界和动作返回的记录版次均可从 HTTP 响应核查。
