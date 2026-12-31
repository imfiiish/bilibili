# Bilibili 公开 Web API 文档

本文件为独立的 Bilibili 公开 Web API 参考文档，说明请求基础信息、鉴权与签名（WBI）、通用响应结构、常见错误码及各业务端点。具体返回字段以实际接口响应为准。

## 1. 基础信息

| 项目 | 值 |
|---|---|
| Web API Base | `https://api.bilibili.com` |
| Live API Base | `https://api.live.bilibili.com` |
| 请求方法 | `GET` |
| 默认 User-Agent | Chrome 124 / Linux x86_64 |
| 默认 Referer | `https://www.bilibili.com/` |
| 响应格式 | JSON（部分接口为 XML / protobuf） |
| 认证方式 | 匿名 Cookie（`buvid3` / `buvid4`），或登录态 Cookie |

### 1.1 匿名 Cookie 引导

1. 请求 `https://www.bilibili.com/` 获取 `buvid3`。
2. 请求 `https://api.bilibili.com/x/frontend/finger/spi` 获取 `b_3` / `b_4`，写入 `buvid3` / `buvid4`。
3. 请求 `https://api.bilibili.com/x/web-interface/nav` 获取 `wbi_img.img_url` / `sub_url`，生成 `mixinKey`。

需要登录态的接口可附加 Cookie（格式 `k1=v1; k2=v2`），常用字段：`SESSDATA`、`bili_jct`、`DedeUserID`。

### 1.2 WBI 签名

标记为 WBI 的接口需在查询参数中追加 `wts` 和 `w_rid`：

1. 将参数名与参数值中的 `!'()*` 字符过滤。
2. 按参数名升序排列，URL 编码后拼接为 `k=v&...`。
3. 追加 `wts=<unix_seconds>`。
4. 计算 `md5(query + mixinKey)` 得到 `w_rid`。
5. `mixinKey` 由 `imgKey + subKey`（取 `img_url` / `sub_url` 文件名去扩展名）经固定 64 位置换表 `mixinKeyEncTab` 取前 32 位。

---

## 2. 通用响应结构

### 2.1 JSON 接口

```json
{
  "code": 0,
  "message": "0",
  "ttl": 1,
  "data": {}
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| `code` | number | `0` 成功，非 0 为业务/风控错误 |
| `message` | string | 错误信息 |
| `ttl` | number | 缓存 TTL |
| `data` | object/array | 业务数据 |

常见错误码：

| code | 含义 |
|---|---|
| `-352` | 风控校验失败（常需重试、慢速或 Cookie） |
| `-412` | 请求被风控拦截 |
| `-509` | 限频 |
| `53013` | 隐私设置不可见 |

### 2.2 弹幕 XML（`video.dm_xml`）

`GET /x/v1/dm/list.so?oid={cid}` 返回 deflate 压缩 XML，主要字段：

| path | 类型 | 说明 |
|---|---|---|
| `meta.chatserver` | string | 弹幕服务器 |
| `meta.chatid` | string | 弹幕池 ID |
| `meta.mission` | number | 任务 ID |
| `meta.maxlimit` | number | 最大弹幕数 |
| `meta.state` | number | 状态 |
| `meta.real_name` | number | 实名状态 |
| `meta.source` | string | 来源 |
| `danmaku.progress_ms` | number | 弹幕时间（毫秒） |
| `danmaku.mode` | number | 弹幕模式 |
| `danmaku.fontsize` | number | 字号 |
| `danmaku.color` | number | 颜色（十进制 RGB） |
| `danmaku.timestamp` | number | 发送时间戳 |
| `danmaku.pool` | number | 弹幕池 |
| `danmaku.uid_hash` | string | 用户 hash |
| `danmaku.dmid` | string | 弹幕 ID |
| `danmaku.extra` | string | 扩展字段 |
| `danmaku.text` | string | 弹幕文本 |

### 2.3 弹幕配置 Protobuf（`video.dm_view`）

`GET /x/v2/dm/web/view?oid={cid}&pid={aid}&type=1` 返回 protobuf（`DmWebViewReply`）。

---

## 3. 端点列表

### 3.1 视频

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `video.view` | 视频详情 | `/x/web-interface/view` | `bvid` | 基础视频信息、stat、owner、pages、rights 等 |
| `video.detail` | 视频详情聚合 | `/x/web-interface/view/detail` | `bvid` | 含相关推荐、标签等聚合数据 |
| `video.pagelist` | 分P列表 | `/x/player/pagelist` | `bvid` | |
| `video.player_v2` | 播放器信息 | `/x/player/wbi/v2` | `bvid`,`cid`,`aid` | WBI；含字幕、高能进度条 |
| `video.playurl` | 取流地址 | `/x/player/wbi/playurl` | `bvid`,`cid`,`qn=64`,`fnval=4048`,`fourk=1` | WBI；高清需登录 |
| `video.online_total` | 同时在看 | `/x/player/online/total` | `bvid`,`cid` | |
| `video.tags` | 视频标签 | `/x/tag/archive/tags` | `bvid` | |
| `video.related` | 相关推荐 | `/x/web-interface/archive/related` | `bvid` | |
| `video.desc` | 视频简介 | `/x/web-interface/archive/desc` | `bvid` | |
| `video.coins` | 投币数 | `/x/web-interface/archive/coins` | `bvid` | 需登录 |
| `video.videoshot` | 预览图/雪碧图 | `/x/player/videoshot` | `bvid`,`index=1` | |
| `video.dm_view` | 弹幕配置 | `/x/v2/dm/web/view` | `oid=cid`,`pid=aid`,`type=1` | protobuf |
| `video.dm_xml` | 弹幕列表 | `/x/v1/dm/list.so` | `oid=cid` | XML |
| `video.ai_conclusion` | AI 总结 | `/x/web-interface/view/conclusion/get` | `bvid`,`cid`,`up_mid` | WBI；需登录且视频支持 |
| `video.archive_relation` | 互动状态 | `/x/web-interface/archive/relation` | `bvid` | 需登录 |

### 3.2 评论

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `comment.main` | 主评论列表 | `/x/v2/reply` | `type=1`,`oid=aid`,`pn=1`,`sort=2`,`ps=20` | 顶层评论 `rpid` 可作为楼中楼 `root` |
| `comment.hot` | 热门评论 | `/x/v2/reply/hot` | `type=1`,`oid=aid`,`pn=1`,`ps=20` | 匿名常无 `replies` |
| `comment.reply` | 楼中楼回复 | `/x/v2/reply/reply` | `type=1`,`oid=aid`,`root={rpid}`,`pn=1`,`ps=20` | |

### 3.3 用户 / UP主

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `user.card` | 用户名片 | `/x/web-interface/card` | `mid`,`photo=true` | |
| `user.relation_stat` | 关注/粉丝统计 | `/x/relation/stat` | `vmid=mid` | |
| `user.info` | 用户空间信息 | `/x/space/wbi/acc/info` | `mid` + `dm_img_*` | WBI；Referer space；易 -352 |
| `user.arc_search` | 用户投稿视频 | `/x/space/wbi/arc/search` | `mid`,`pn=1`,`ps=5`,`order=pubdate` | WBI |
| `user.archive_stat` | 播放/阅读统计 | `/x/space/upstat` | `mid` | WBI；需登录 |
| `user.relation_fans` | 粉丝列表 | `/x/relation/fans` | `vmid=mid`,`pn=1`,`ps=5` | 需登录 |
| `user.relation_following` | 关注列表 | `/x/relation/followings` | `vmid=mid`,`pn=1`,`ps=5` | 需登录 |
| `user.notice` | 用户公告 | `/x/space/notice` | `mid` | |
| `user.article` | 用户专栏列表 | `/x/space/wbi/article` | `mid`,`pn=1`,`ps=5` | WBI |
| `user.bangumi` | 用户追番 | `/x/space/bangumi/follow/list` | `vmid=mid`,`type=1`,`follow_status=0`,`pn=1`,`ps=5` | 需登录/隐私 |
| `user.setting` | 空间隐私设置 | `/x/space/setting` | `mid` | |
| `user.fav_folder` | 收藏夹列表 | `/x/v3/fav/folder/created/list` | `up_mid=mid`,`pn=1`,`ps=5` | WBI；需登录 |

空间类接口附带参数：`dm_img_list=[]`、`dm_img_str`、`dm_cover_img_str`、`dm_img_inter`；请求头 `Referer: https://space.bilibili.com/{mid}`。

### 3.4 动态

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `dynamic.space` | 用户动态 | `/x/polymer/web-dynamic/v1/feed/space` | `host_mid=mid`,`features=itemOpusStyle,listOnlyfans,opusBigCover,onlyfansVote` | 返回 `data.items[].id_str` 可作为动态 ID |
| `dynamic.detail` | 动态详情 | `/x/polymer/web-dynamic/v1/detail` | `id={dynamic_id}`,`features=itemOpusStyle` | 风控敏感 |

### 3.5 发现 / 排行 / 搜索

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `list.popular` | 热门视频 | `/x/web-interface/popular` | `pn=1`,`ps=5` | |
| `list.popular_precious` | 入站必刷 | `/x/web-interface/popular/precious` | `page=1`,`page_size=5` | |
| `list.popular_series` | 每周必看列表 | `/x/web-interface/popular/series/list` | - | |
| `list.popular_series_one` | 每周必看详情 | `/x/web-interface/popular/series/one` | `number=404` | |
| `list.ranking_v2` | 全站排行榜 | `/x/web-interface/ranking/v2` | `rid=0`,`type=all`,`web_location=333.934` | WBI；易 -352 |
| `list.ranking_region` | 分区排行榜 | `/x/web-interface/ranking/region` | `rid=1` | |
| `list.newlist` | 分区最新视频 | `/x/web-interface/newlist` | `rid=1`,`pn=1`,`ps=5` | |
| `list.rcmd` | 首页推荐 | `/x/web-interface/index/top/rcmd` | `fresh_type=3`,`ps=5` | |
| `list.online` | 全站在线人数 | `/x/web-interface/online` | - | |
| `list.search_all` | 综合搜索 | `/x/web-interface/search/all/v2` | `keyword=test`,`page=1` | |
| `list.search_video` | 搜索视频 | `/x/web-interface/search/type` | `search_type=video`,`keyword=test`,`page=1` | |
| `list.search_user` | 搜索用户 | `/x/web-interface/search/type` | `search_type=bili_user`,`keyword=碧诗`,`page=1` | |
| `list.search_live` | 搜索直播 | `/x/web-interface/search/type` | `search_type=live`,`keyword=游戏`,`page=1` | |
| `list.search_article` | 搜索专栏 | `/x/web-interface/search/type` | `search_type=article`,`keyword=test`,`page=1` | |
| `list.search_bangumi` | 搜索番剧 | `/x/web-interface/search/type` | `search_type=media_bangumi`,`keyword=test`,`page=1` | |
| `list.search_hot` | 热搜 | `/x/web-interface/wbi/search/square` | `limit=10` | WBI |
| `list.search_default` | 搜索默认词 | `/x/web-interface/wbi/search/default` | - | WBI |
| `list.search_suggest` | 搜索联想词 | `/x/web-interface/suggest` | `term=test` | |

### 3.6 番剧 / 影视（PGC）

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `pgc.season` | 番剧详情 | `/pgc/view/web/season` | `season_id` | |
| `pgc.rank` | 番剧排行 | `/pgc/web/rank/list` | `day=3`,`season_type=1` | |
| `pgc.timeline` | 番剧时间表 | `/pgc/web/timeline` | `types=1`,`before=1`,`after=1` | |
| `pgc.index` | 番剧索引 | `/pgc/season/index/result` | `season_type=1`,`page=1`,`pagesize=5`,`order=3`,`st=1`,`sort=0`,`type=1` | |

### 3.7 直播（Base: `https://api.live.bilibili.com`）

直播类接口请求头：`Referer: https://live.bilibili.com/`、`Origin: https://live.bilibili.com`。

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `live.room_info` | 直播间信息 | `/room/v1/Room/get_info` | `room_id` | |
| `live.room_init` | 直播间初始化 | `/room/v1/Room/room_init` | `id=room_id` | 返回真实房号 |
| `live.master_info` | 主播信息 | `/live_user/v1/Master/info` | `uid=mid` | |
| `live.info_by_room` | 直播间聚合信息 | `/xlive/web-room/v1/index/getInfoByRoom` | `room_id` | 易 -352 |
| `live.playinfo` | 直播取流信息 | `/xlive/web-room/v2/index/getRoomPlayInfo` | `room_id`,`protocol=0,1`,`format=0,1,2`,`codec=0,1`,`qn=10000`,`noPlayAuth=1`,`ptype=8` | |
| `live.list` | 直播分区列表 | `/xlive/web-interface/v1/second/getList` | `platform=web`,`parent_area_id=1`,`area_id=0`,`page=1` | 易 -352 |
| `live.area_list` | 直播分区列表 | `/room/v1/area/getList` | `need_http_referer=https://live.bilibili.com/` | |
| `live.recommend` | 直播推荐列表 | `/xlive/web-interface/v1/index/getList` | `platform=web`,`page=1` | |

### 3.8 专栏 / 其他

| ID | 名称 | URL | 主要参数 | 备注 |
|---|---|---|---|---|
| `article.viewinfo` | 专栏数据 | `/x/article/viewinfo` | `id=article_id` | |
| `article.view` | 专栏正文 | `/x/article/view` | `id=article_id` | 限频较严（-509） |
| `meta.nav` | 导航/登录态 | `/x/web-interface/nav` | - | 返回 WBI key 与登录信息 |
| `meta.finger_spi` | 指纹设备 ID | `/x/frontend/finger/spi` | - | 返回 `b_3`/`b_4` |

---

## 4. 示例参数值

| 参数 | 示例值 | 说明 |
|---|---|---|
| `bvid` | `BV1GJ411x7h7` | 视频 BV 号 |
| `aid` | `80433022` | 视频 av 号 |
| `cid` | `137649199` | 视频分P cid |
| `mid` | `546195` | 用户 mid |
| `season_id` | `33378` | 番剧 season_id |
| `room_id` | `21452505` | 直播间房号 |
| `article_id` | `1` | 专栏 ID |
| `dynamic_id` | `1283391637476606018` | 动态 ID |
| `root` | 评论 `rpid` | 楼中楼根评论 ID |

---

## 5. 风控与请求建议

- 遇到 HTTP `412`/`429`/`503` 或 API `-352` 时降低频率并重试；`-509` 为限频，建议等待后重试。
- 建议请求间隔不低于 400ms，避免高频并发。
- 部分接口需要登录态 Cookie 或特定 `Referer`（视频页、空间页、直播页）。
- 仅访问公开接口，不绕过验证码或付费内容；遵守平台条款。
- 接口路径与返回字段可能随 B 站版本调整，以实际请求为准。
