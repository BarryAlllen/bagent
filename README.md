# bagent

`bagent` 现在支持将多轮会话持久化到数据库，并通过可插拔的后端设计扩展到更多存储实现。

## 默认支持的会话存储后端

- `sqlite`
- `mysql`

默认使用 `sqlite`，数据库文件路径为 `.data/sessions.db`。

## 配置方式

推荐先复制 `.env.example`，再按环境调整 `.env.development` / `.env.test` / `.env.production`。

当前项目用到的配置已经全部列在 `.env.example` 里。

### 1. SQLite

```env
SESSION_BACKEND=sqlite
SESSION_SQLITE_PATH=/absolute/path/to/sessions.db
```

也可以直接给统一连接串：

```env
SESSION_BACKEND=sqlite
SESSION_DATABASE_URL=sqlite:////absolute/path/to/sessions.db
```

### 2. MySQL

方式一，使用独立配置项：

```env
SESSION_BACKEND=mysql
SESSION_MYSQL_HOST=127.0.0.1
SESSION_MYSQL_PORT=3306
SESSION_MYSQL_USER=root
SESSION_MYSQL_PASSWORD=your_password
SESSION_MYSQL_DATABASE=bagent
```

方式二，使用统一连接串：

```env
SESSION_BACKEND=mysql
SESSION_DATABASE_URL=mysql://root:your_password@127.0.0.1:3306/bagent
```

## 使用方式

相同的 `session_id` 会自动恢复历史消息：

```bash
bagent --session-id demo
```

单轮提问也会读写同一个会话：

```bash
bagent --session-id demo -q "帮我总结一下上一次的问题"
```

## 扩展存储后端

存储层位于 `src/bagent/store/` 目录。
如果你后续想增加 PostgreSQL、Redis 或别的实现，只需要：

1. 在 [src/bagent/store/base.py](/Users/barry/workspace/code/bagent/src/bagent/store/base.py:1) 约定的接口下新增一个实现类。
2. 在 [src/bagent/store/factory.py](/Users/barry/workspace/code/bagent/src/bagent/store/factory.py:1) 中注册新的 backend 分支。
3. 在 [src/bagent/settings.py](/Users/barry/workspace/code/bagent/src/bagent/settings.py:1) 中补充对应配置项。
