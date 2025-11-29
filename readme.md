<!--
 * @Description: file content
 * @Author: Heric Young
 * @Date: 2025-11-30 02:59:11
 * @LastEditors: Heric Young
 * @LastEditTime: 2025-11-30 02:59:28
-->

deploy:

```
adk deploy agent_engine \
    --project=gen-lang-client-0036960077 \
    --region=us-central1 \
    --staging_bucket=gs://kaggle_4_hericyoung \
    --display_name="competitor_insight_app" \
    ./competitor_insight_agent
```
