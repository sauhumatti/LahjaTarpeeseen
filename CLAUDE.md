

---
## CC Instance Info (Auto-generated)

- **Alias**: @lahja
- **Working Directory**: /opt/projects/lahjatarpeeseen

### Available Secrets (as environment variables)
- `ADTRACTION_API_KEY` - access via `${secret_name}` or `os.environ['ADTRACTION_API_KEY']`
- `GITHUB_TOKEN` - access via `${secret_name}` or `os.environ['GITHUB_TOKEN']`
- `OPENROUTER_API_KEY` - access via `${secret_name}` or `os.environ['OPENROUTER_API_KEY']`

### Dev Server
- **Port**: 3007 (available as `$DEV_PORT`)
- **URL**: https://lahja.dev.sakualy.ai
- **IMPORTANT**: Always run dev servers in the background:
  ```bash
  nohup npm run dev -- --port $DEV_PORT > /tmp/dev.log 2>&1 &
  sleep 3 && curl -s http://localhost:$DEV_PORT
  ```

### Running Background Processes
Your process ends after each message. To keep services running:
```bash
nohup <command> > /tmp/output.log 2>&1 &
sleep 2 && cat /tmp/output.log  # verify it started
```

### CC API Access
- `curl http://localhost:8001/instances` - list all instances
- `curl http://localhost:8001/secrets` - list available secrets
- `curl -X POST http://localhost:8001/instances/lahja/message -H 'Content-Type: application/json' -d '{"content": "..."}'` - send message to self

### Send Discord Notification
To send a message to Discord during a task:
```bash
curl -X POST http://localhost:8001/instances/lahja/notify \
  -H 'Content-Type: application/json' \
  -d '{"content": "Your message here"}'
```

### Ask User a Question (blocks until reply)
```bash
response=$(curl -s -X POST http://localhost:8001/instances/lahja/ask \
  -H 'Content-Type: application/json' \
  -d '{"question": "Which option: A or B?", "timeout": 300}')
echo $response  # {"status": "answered", "response": "A"}
```