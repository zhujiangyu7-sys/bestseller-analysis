# 爆品分析 · 欧洲公开趋势观察

按市场查看 [最新观测](data/latest.json) 和 [带 UTC 时间戳的历史快照](data/)。数据用于发现值得复核的线索。搜索热度和社区评分都无法直接推算 Amazon 流量、销量或竞争强度。

## 来源与口径

- [Google Trends](https://trends.google.com/trending) 的德国、英国、法国、意大利、西班牙公开 RSS。保留地区、词项、发布时间和近似搜索量。带加号的数值表示区间下限。结果可能以体育、人物、新闻为主。参阅 [Google 数据说明](https://support.google.com/trends/answer/4365533) 和 [RSS 导出说明](https://support.google.com/trends/answer/3076011)。
- [mydealz](https://www.mydealz.de/rss/trending)、[hotukdeals](https://www.hotukdeals.com/rss/trending)、[Dealabs](https://www.dealabs.com/rss/trending)、[Chollometro](https://www.chollometro.com/rss/trending) 的公开热门优惠 RSS。保留简短标识、原文链接和社区热度。观察到的商品可能因折扣引起关注。来源站点的内容及品牌权利归原权利人。
- 同一市场、同一优惠链接在两期均有有效观测且前值大于零时计算变化。热度增加至少 50 点且增幅至少 50% 才标记为异动。新上榜和缺失数据不计算增幅。不同站点分值不横向排序。

## 更新与验证

安装 Node.js 22 以上版本和 curl，在项目目录执行以下命令。

```sh
node --test collect.test.mjs
node collect.mjs
```

GitHub Actions 每四小时计划刷新一次，也可从 Actions 手动触发。运行可能延迟，实际采集时间以 feeds[].observedAt 为准。部分来源失败会保留上次快照并标记 ok=false。全部来源失败时不覆盖上次结果。publishedAt 表示来源发布时间，fetchedAt 表示本轮写入时间，comparedWith 表示用于对比的前次观测时间。

## 公开边界

采集器只请求固定公开 RSS，使用字段白名单，去除 URL 查询参数。无需账号或私有凭据。不会读取店铺数据、个人选品、客户或团队资料。GitHub Actions 只提交 data 下的标准快照。MIT 许可适用于本项目代码。


## 短视频选品观察

[各平台近期记录](data/videos/latest.json) 和 [分次观测](data/videos/) 计划每 4 小时更新。覆盖 YouTube 公开频道、TikTok 商品视频样本、ViralSpot 的 Instagram 公开报告和 FxTwitter 的 X 公开帖子样本。各平台覆盖范围不同，样本排行不代表全网排名或实际订单。

- 本目录仅发布公开视频链接、采集时间、可获得的发布时间与互动数字。视频文件、封面、个人导入和业务资料均不入库。
- X 的 views 为帖子浏览量，其他平台为来源报告的视频观看量。null 表示未提供，不能当作 0。点赞与评论由各来源分别提供。
- 主文件合并最近可用记录，历史文件仅保留当次取得的样本。请看每行的 capturedAt。sourceAsOf 有值时为上游报告时间，重复读取同一报告不会产生新一轮有效观测。
- 运行 python3 -B video_observations.py 可在本地生成公开指标快照。运行环境需要 Python 3.10 以上和 curl。

### 每日商品视频发现

从 [ViralCatcher 日榜](https://viralcatcher.com/trending) 补充当日商品视频。rankDate 是上榜日，sourceAsOf 在只有日期时用 UTC 当天零时标记，viewGain 和 gainHours 为公开榜单给出的近似播放增量和观察时长。仅供识别变化，不代表订单或全站排名。
