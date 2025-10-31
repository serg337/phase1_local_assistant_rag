python -m vllm.entrypoints.openai.api_server \
 --model mistralai/Mistral-7B-Instruct-v0.2 \
 --host 127.0.0.1 \
 --port 8000 \
 --gpu-memory-utilization 0.80 \
 --max-model-len 32768 \
 --dtype auto

rm -rf data/chroma

uv run python -m app.ingest --config configs/rag.yaml

uv run python -m app.rag_answer "In 3 bullets, summarize accountability leadership. Cite sources." --debug
