# File inventory

Automatically generated static inventory of the current project tree. Python entries show top-level class and function definitions; this is a navigation aid, **not** evidence that each function or external integration has been behaviorally verified.

| File | Lines | Top-level definitions |
|---|---:|---|
| `.github/workflows/publish.yml` | 54 | Documentation, configuration or design asset |
| `.gitignore` | 16 | Documentation, configuration or design asset |
| `CHANGELOG.md` | 66 | Documentation, configuration or design asset |
| `CONTRIBUTING.md` | 82 | Documentation, configuration or design asset |
| `LICENSE` | 29 | Documentation, configuration or design asset |
| `LICENSE-APACHE-2.0.txt` | 202 | Documentation, configuration or design asset |
| `MANIFEST.in` | 6 | Documentation, configuration or design asset |
| `PYPI_README.md` | 77 | Documentation, configuration or design asset |
| `README.md` | 283 | Documentation, configuration or design asset |
| `devsllm/__init__.py` | 48 | Imports/constants or package marker |
| `devsllm/api/__init__.py` | 427 | `_QuietServer`, `_now`, `_completion`, `_delta`, `make_handler`, `DevsLLMServer`, `serve`, `main` |
| `devsllm/catalog.py` | 107 | `_provider_classes`, `Catalog`, `providers_with_models` |
| `devsllm/cli.py` | 256 | `_client`, `_write`, `_message`, `cmd_ask`, `cmd_chat`, `cmd_models`, `cmd_providers`, `cmd_serve`, … |
| `devsllm/client.py` | 457 | `ProviderError`, `NoProviderAvailable`, `_providers`, `_models_of`, `_text`, `_usable`, `Completions`, `Chat`, … |
| `devsllm/core.py` | 517 | `AIProviderError`, `ModelList`, `SimpleModelList`, `Tool`, `Provider` |
| `devsllm/discovery.py` | 282 | `ModelFetcherCache`, `BackgroundModelFetcher` |
| `devsllm/errors.py` | 408 | `DevsLLME`, `ModelNotFoundError`, `MissingRequirementsError`, `APIConnectionError`, `AuthenticationError`, `RatelimitE`, `ConversationLimitException`, `TimeoutE`, … |
| `devsllm/helpers.py` | 100 | `_expand_proxy_tb_alias`, `json_dumps`, `json_loads`, `_extract_vqd`, `_text_extract_json`, `_normalize`, `_normalize_url`, `_calculate_distance` |
| `devsllm/identity/__init__.py` | 29 | Imports/constants or package marker |
| `devsllm/identity/constants.py` | 67 | Imports/constants or package marker |
| `devsllm/identity/smith.py` | 537 | `AgentSmith` |
| `devsllm/net/__init__.py` | 114 | `get_args_from_cdp` |
| `devsllm/net/_http/__init__.py` | 96 | Imports/constants or package marker |
| `devsllm/net/_http/async_client.py` | 399 | `_run`, `AsyncResponse`, `AsyncClient`, `_AsyncStreamCtx` |
| `devsllm/net/_http/auth.py` | 191 | `AuthBase`, `BasicAuth`, `BearerAuth`, `_parse_digest_challenge`, `DigestAuth`, `resolve_auth` |
| `devsllm/net/_http/client.py` | 464 | `build_body`, `make_request_spec`, `Client`, `_needs_challenge`, `_apply_auth`, `_follow_redirect`, `_StreamContext`, `request`, … |
| `devsllm/net/_http/compat.py` | 372 | `_first_proxy`, `Session`, `AsyncSession`, `request`, `get`, `post`, `put`, `patch`, … |
| `devsllm/net/_http/exceptions.py` | 106 | `HTTPLLError`, `HTTPError`, `ConnectError`, `ReadError`, `ProxyError`, `SSLError`, `TimeoutError`, `TooManyRedirects`, … |
| `devsllm/net/_http/models.py` | 404 | `Headers`, `Cookies`, `Response`, `_split_respecting_quotes`, `_parse_link_header` |
| `devsllm/net/_http/multipart.py` | 118 | `_guess_type`, `_read_part_data`, `encode_multipart` |
| `devsllm/net/_http/netconfig.py` | 102 | `_get_env`, `no_proxy_match`, `env_proxy_for`, `match_mount`, `best_mount`, `netrc_auth` |
| `devsllm/net/_http/sse.py` | 84 | `ServerSentEvent`, `iter_sse_events` |
| `devsllm/net/_http/transport/__init__.py` | 38 | `get_async_transport` |
| `devsllm/net/_http/transport/base.py` | 191 | `Timeout`, `ProxyInfo`, `RequestSpec`, `SyncTransport`, `AsyncTransport`, `_load_cert`, `build_ssl_context`, `iter_or_repeat` |
| `devsllm/net/_http/transport/browser_profiles.py` | 286 | `normalize_browser_type`, `_Profile`, `_family_of`, `_user_agent`, `_sec_ch_ua`, `_platform_header`, `_is_chromium`, `default_headers`, … |
| `devsllm/net/_http/transport/impersonation.py` | 431 | `register_sync_backend`, `_primp_available`, `_map_target`, `_PrimpBase`, `PrimpImpersonationTransport`, `PrimpPlainTransport`, `StdImpersonationTransport`, `_body_bytes`, … |
| `devsllm/net/_http/transport/proxy.py` | 182 | `_new_socket`, `_negotiate_socks5`, `_skip_socks5_addr`, `_is_ip`, `_recv_exact`, `_connect_tunnel`, `open_socket` |
| `devsllm/net/_http/transport/std_async.py` | 58 | `AsyncTransportFromSync` |
| `devsllm/net/_http/transport/std_sync.py` | 391 | `_host_header`, `_encode_headers`, `_decompress_factory`, `_proxy_key`, `_tls_key`, `SyncStdTransport`, `_is_keep_alive`, `_parse_status`, … |
| `devsllm/net/_http/urls.py` | 95 | `encode_params`, `_scalar`, `build_url`, `_join`, `SplitURL` |
| `devsllm/net/agent_browser_stealth_plugin.py` | 115 | `reply`, `main` |
| `devsllm/net/backends/__init__.py` | 117 | `resolve_engine`, `create_backend` |
| `devsllm/net/backends/agentbrowser.py` | 413 | `find_agent_browser`, `stealth_plugin_env`, `_encode_js`, `_CLI`, `AgentBrowserBackend`, `_cli_alive` |
| `devsllm/net/backends/base.py` | 97 | `BaseBackend` |
| `devsllm/net/backends/native.py` | 567 | `NativeCDPBackend`, `expr_marker_scan` |
| `devsllm/net/browserproc.py` | 478 | `find_lightpanda_path`, `find_chrome_binary`, `cdp_alive`, `free_port`, `_chrome_user_agent`, `launch_stealth_chrome`, `launch_lightpanda`, `_Lease`, … |
| `devsllm/net/cdp.py` | 351 | `CDPSession`, `_rand`, `SyncCDPSession` |
| `devsllm/net/native_cdp.py` | 290 | `CDPError`, `discover_ws_path`, `CDPClient` |
| `devsllm/net/native_ws.py` | 241 | `WebSocketError`, `WsConnection` |
| `devsllm/net/proxy_auth.py` | 86 | `ProxySpec`, `resolve_proxy_str`, `parse_proxy` |
| `devsllm/net/proxy_manager.py` | 539 | `ProxyManager` |
| `devsllm/net/stealth.py` | 123 | `masked_chrome_user_agent`, `no_headless_token`, `should_mask_engine_ua` |
| `devsllm/prompts.py` | 364 | `AwesomePrompts` |
| `devsllm/providers/Auth/__init__.py` | 31 | Imports/constants or package marker |
| `devsllm/providers/Auth/cerebras.py` | 298 | `Completions`, `Chat`, `Cerebras` |
| `devsllm/providers/Auth/deep_ai.py` | 520 | `Completions`, `Chat`, `DeepAI` |
| `devsllm/providers/Auth/groq.py` | 409 | `Completions`, `Chat`, `Groq` |
| `devsllm/providers/Auth/huggingface.py` | 319 | `Completions`, `Chat`, `HuggingFace` |
| `devsllm/providers/Auth/nvidia.py` | 316 | `Completions`, `Chat`, `Nvidia` |
| `devsllm/providers/Auth/openrouter.py` | 335 | `Completions`, `Chat`, `OpenRouter` |
| `devsllm/providers/Auth/sambanova.py` | 393 | `Completions`, `Chat`, `Sambanova` |
| `devsllm/providers/Auth/textpollinations.py` | 396 | `Completions`, `Chat`, `TextPollinations` |
| `devsllm/providers/Auth/together_ai.py` | 399 | `Completions`, `Chat`, `TogetherAI` |
| `devsllm/providers/Auth/two_ai.py` | 276 | `Completions`, `Chat`, `TwoAI` |
| `devsllm/providers/Auth/uncensoredchat.py` | 351 | `Completions`, `Chat`, `UncensoredChat` |
| `devsllm/providers/Auth/upstage.py` | 475 | `Completions`, `Chat`, `Upstage` |
| `devsllm/providers/Auth/zenmux.py` | 385 | `Completions`, `Chat`, `Zenmux` |
| `devsllm/providers/README.md` | 51 | Documentation, configuration or design asset |
| `devsllm/providers/__init__.py` | 146 | Imports/constants or package marker |
| `devsllm/providers/ai4chat.py` | 1147 | `Completions`, `Chat`, `AI4Chat` |
| `devsllm/providers/aiforg.py` | 325 | `_SSEParser`, `Completions`, `Chat`, `AIForg` |
| `devsllm/providers/akashgpt.py` | 219 | `Completions`, `Chat`, `AkashGPT` |
| `devsllm/providers/allenai.py` | 589 | `_build_script`, `_NDJSONParser`, `_wait_for_ready`, `_attempt`, `_run_browser`, `_stream_deltas`, `Completions`, `Chat`, … |
| `devsllm/providers/askmeai.py` | 451 | `_content_to_text`, `_signing_key`, `_checksum`, `_scramble`, `_noise`, `sign_token`, `_iter_events`, `_utc_offset_minutes`, … |
| `devsllm/providers/base.py` | 778 | `ToolDefinition`, `FunctionParameters`, `FunctionDefinition`, `Tool`, `BaseCompletions`, `BaseChat`, `OpenAICompatibleProvider` |
| `devsllm/providers/chatbotchatapp.py` | 440 | `_iter_json_objects`, `_content_to_text`, `Completions`, `Chat`, `ChatBotChatApp` |
| `devsllm/providers/chatgpt.py` | 720 | `_ensure_session`, `ChatGPTReversed`, `_build_prompt`, `_conversation_script`, `_extract_text`, `_wait_for_challenge`, `_run_browser`, `_stream_conversation`, … |
| `devsllm/providers/chatjimmy.py` | 138 | `remove_stats`, `Completions`, `Chat`, `ChatJimmy` |
| `devsllm/providers/deepinfra.py` | 557 | `_resolve_proxy`, `_build_script`, `_SSEParser`, `_run_browser`, `_stream_deltas`, `Completions`, `Chat`, `DeepInfra` |
| `devsllm/providers/gemini.py` | 394 | `_resolve_model`, `_convert_messages`, `_iter_wrb_payloads`, `_extract_response_content`, `_extract_response_part`, `Completions`, `Chat`, `Gemini` |
| `devsllm/providers/gptfree.py` | 437 | `_to_data_uri`, `_encode_image`, `Completions`, `Chat`, `GptFree` |
| `devsllm/providers/ibm.py` | 428 | `Completions`, `Chat`, `IBM` |
| `devsllm/providers/k2think.py` | 467 | `_strip_thinking`, `_normalize_model`, `Completions`, `Chat`, `K2Think` |
| `devsllm/providers/liquid.py` | 222 | `_get_user_id`, `Completions`, `Chat`, `Liquid` |
| `devsllm/providers/miklium.py` | 242 | `Completions`, `Chat`, `Miklium` |
| `devsllm/providers/netwrck.py` | 392 | `_looks_like_html`, `_extract_text`, `_error_from_response`, `_chunk_text`, `Completions`, `Chat`, `Netwrck` |
| `devsllm/providers/notegpt.py` | 393 | `Completions`, `Chat`, `NoteGPT` |
| `devsllm/providers/ollama_swarm.py` | 479 | `_cache_dir`, `_seed_file`, `_models_cache_file`, `_get_candidate_servers`, `_fofa_discover`, `_probe_server`, `discover_servers`, `build_model_index`, … |
| `devsllm/providers/pi.py` | 1098 | `_console_lines_js`, `_decode_text_b64`, `_approx_tokens`, `_encode_text_b64`, `_encode_json_b64`, `_WorkerThread`, `_BrowserBackend`, `Completions`, … |
| `devsllm/providers/pydantic_imports.py` | 1 | Imports/constants or package marker |
| `devsllm/providers/rewind.py` | 332 | `Completions`, `Chat`, `RewindAI` |
| `devsllm/providers/toolbaz.py` | 415 | `Completions`, `Chat`, `Toolbaz` |
| `devsllm/providers/typliai.py` | 413 | `generate_random_id`, `Completions`, `Chat`, `TypliAI` |
| `devsllm/providers/utils.py` | 411 | `DictLikeMixin`, `ToolCallType`, `FunctionCall`, `ToolFunction`, `ToolCall`, `CompletionUsage`, `ChoiceDelta`, `ChatCompletionMessage`, … |
| `devsllm/providers/venice.py` | 486 | `_build_venice_script`, `_wait_for_challenge`, `_ensure_session`, `_run_browser`, `_stream_conversation`, `Completions`, `Chat`, `Venice` |
| `devsllm/providers/wisecat.py` | 371 | `Completions`, `Chat`, `WiseCat` |
| `devsllm/providers/zai.py` | 415 | `_build_zai_script`, `_extract_reply`, `_cut_footer`, `_wait_for_idle`, `_ensure_session`, `_run_browser`, `_stream_conversation`, `Completions`, … |
| `devsllm/py.typed` | 0 | Documentation, configuration or design asset |
| `devsllm/streams.py` | 1518 | `_compile_regexes`, `_process_chunk`, `_decode_byte_stream`, `_decode_byte_stream_async`, `_sanitize_stream_sync`, `_sanitize_stream_async`, `sanitize_stream`, `sanitize_stream`, … |
| `devsllm/toolkit.py` | 113 | `timeIt`, `retry` |
| `devsllm/version.py` | 2 | Imports/constants or package marker |
| `docs/API.md` | 166 | Documentation, configuration or design asset |
| `docs/ARCHITECTURE.md` | 134 | Documentation, configuration or design asset |
| `docs/CLI.md` | 147 | Documentation, configuration or design asset |
| `docs/DESIGN.md` | 135 | Documentation, configuration or design asset |
| `docs/GETTING_STARTED.md` | 144 | Documentation, configuration or design asset |
| `docs/PROVIDERS.md` | 156 | Documentation, configuration or design asset |
| `docs/README.md` | 37 | Documentation, configuration or design asset |
| `docs/RECIPES.md` | 255 | Documentation, configuration or design asset |
| `docs/RELEASING.md` | 130 | Documentation, configuration or design asset |
| `docs/RELIABILITY.md` | 36 | Documentation, configuration or design asset |
| `docs/SERVER.md` | 93 | Documentation, configuration or design asset |
| `docs/TESTING.md` | 98 | Documentation, configuration or design asset |
| `docs/TROUBLESHOOTING.md` | 152 | Documentation, configuration or design asset |
| `docs/USAGE.md` | 170 | Documentation, configuration or design asset |
| `docs/assets/devsllm-banner.svg` | 14 | Documentation, configuration or design asset |
| `docs/stylesheets/extra.css` | 88 | Documentation, configuration or design asset |
| `examples/quickstart.py` | 40 | Imports/constants or package marker |
| `examples/serve_and_query.py` | 76 | `post`, `main` |
| `mkdocs.yml` | 59 | Documentation, configuration or design asset |
| `pyproject.toml` | 61 | Documentation, configuration or design asset |
| `scripts/prepare_release.py` | 85 | `one_match`, `replace_version`, `main` |
| `scripts/verify_release.py` | 53 | `declared_runtime_version`, `main` |
| `tests/__init__.py` | 0 | Imports/constants or package marker |
| `tests/test_api.py` | 115 | `server`, `_get`, `_post`, `test_health`, `test_model_list_is_openai_shaped`, `test_chat_completion`, `test_chat_requires_messages`, `test_streaming_sse`, … |
| `tests/test_cli.py` | 56 | `test_version_command`, `test_no_command_prints_help`, `test_parser_defaults`, `test_empty_prompt_is_a_usage_error`, `test_ask_streams_from_a_fake_client`, `_StubCompletions`, `_StubClient` |
| `tests/test_client.py` | 236 | `_msg`, `_reply`, `_chunk`, `FakeProvider`, `_client_with`, `test_package_exports_are_text_only`, `test_default_registry_is_populated`, `test_inventory_reports_flags`, … |
| `tests/test_reliability.py` | 125 | `test_explicit_provider_respects_exclusions`, `test_unknown_explicit_provider_does_not_fall_back`, `test_provider_auto_uses_declared_model`, `test_partial_model_resolves_declared_id`, `test_provider_credentials_are_scoped`, `test_api_key_mapping_is_provider_specific`, `test_guarded_thread_does_not_hold_up_caller`, `test_invalid_attempts_are_rejected`, … |
