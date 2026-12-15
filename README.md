# AI 知识库客服一键部署包（ai-kb-deploy-pack）

把公司文档（售后政策、产品说明、常见问题）喂给它，客户提问自动按资料回答。
Docker Compose 一键部署，支持国内大模型（DeepSeek / 通义千问 / 智谱 GLM）和 OpenAI 兼容接口。
适合小商家、售后团队、个人项目快速上线一个「只按自家资料回答」的智能客服。

## 功能

- 文档上传（txt/md 文本）自动切片入库
- 向量检索（本地 TF-IDF，无需额外向量数据库，零依赖）
- 问答接口 + 网页聊天界面（手机电脑都能打开）
- 回答带来源标注，只按知识库答，不编造
- 不填模型 Key 时为离线演示模式（直接返回知识库片段）

## 快速开始（5 分钟）

前置：装好 Docker 和 Docker Compose（服务器/电脑均可，2 核 2G 够用）。

```bash
git clone https://github.com/jay0217-dev/ai-kb-deploy-pack.git
cd ai-kb-deploy-pack
cp .env.example .env   # 编辑 .env：填 LLM_API_KEY、改 ADMIN_TOKEN
docker compose up -d --build
# 浏览器打开 http://你的服务器IP:8000
```

## 导入知识库

上传文件：

```bash
curl -X POST "http://localhost:8000/api/docs/upload?token=你的ADMIN_TOKEN" -F "file=@你的文档.txt"
```

直接贴文本：

```bash
curl -X POST http://localhost:8000/api/docs/text -H 'Content-Type: application/json' \
  -d '{"title":"售后政策","content":"退货政策是……","token":"你的ADMIN_TOKEN"}'
```

包内 `sample_docs/` 有两份示例文档，可先导入试效果，再换成自己的。

## 配置说明（.env）

- `PORT`：访问端口，默认 8000
- `LLM_BASE_URL`：模型接口地址（OpenAI 兼容格式）
- `LLM_API_KEY`：模型 Key，不填为离线演示模式
- `LLM_MODEL`：模型名
- `ADMIN_TOKEN`：上传文档的管理口令，务必修改

国内模型推荐：

- DeepSeek：https://api.deepseek.com/v1 ，模型 deepseek-chat
- 通义千问：https://dashscope.aliyuncs.com/compatible-mode/v1 ，模型 qwen-plus
- 智谱 GLM：https://open.bigmodel.cn/api/paas/v4 ，模型 glm-4-flash（有免费额度）

## 接口

- `GET /` 网页聊天界面
- `POST /api/chat` 问答 `{"question":"退货多久退款"}`
- `POST /api/docs/upload?token=...` 上传文档
- `POST /api/docs/text` 贴文本入库
- `GET /api/docs` 查看已入库文档
- `GET /health` 健康检查

## 常见问题

**Q：没有服务器能用吗？** 本地电脑装 Docker 也能跑；对外给客户用建议云服务器（2 核 2G 约几十元/月）。

**Q：回答不准？** 先看知识库有没有对应内容；文档一问一答式写效果最好。

**Q：数据安全吗？** 知识库存本地 data/，不上传第三方；提问时相关片段发给所选大模型接口。

**Q：怎么更新文档？** 重新上传追加；清空删 data/kb.json 后重启。

**Q：端口被占？** 改 .env 里 PORT 后 docker compose up -d。

## 付费版 / 定制部署服务

开源版可免费自用。需要以下服务可联系作者：

- **代部署**：帮你在云服务器上装好、配好模型、导入你的文档，交付可用链接
- **定制版**：接入微信/企业微信、专属界面、多知识库、权限管理、数据统计
- **长期维护**：模型切换、文档更新、故障排查包月服务

联系方式：<!-- TODO: 填微信/邮箱 -->（GitHub Issue 留言也可以）

## License

MIT，见 [LICENSE](LICENSE)。
