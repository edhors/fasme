from langchain_core.language_models.chat_models import BaseChatModel


class ResponseProvider:
    @staticmethod
    def create_provider(provider_type: str, **config) -> BaseChatModel:
        provider_type = provider_type.lower()

        if provider_type == "google":
            return ResponseProvider._create_google(**config)
        elif provider_type == "openai":
            return ResponseProvider._create_openai(**config)
        elif provider_type == "anthropic":
            return ResponseProvider._create_anthropic(**config)
        elif provider_type == "mistral":
            return ResponseProvider._create_mistral(**config)
        elif provider_type == "huggingface":
            return ResponseProvider._create_huggingface(**config)
        elif provider_type == "zhipuai":
            return ResponseProvider._create_zhipuai(**config)
        elif provider_type == "ollama":
            return ResponseProvider._create_ollama(**config)
        else:
            supported = ["google", "openai", "anthropic", "mistral", "huggingface", "zhipuai", "ollama"]
            raise ValueError(
                f"Unsupported provider type: {provider_type}. "
                f"Supported types are: {', '.join(supported)}"
            )

    @staticmethod
    def _limits(config) -> dict:
        """Request timeout and retry count, if configured."""
        return {k: config[k] for k in ("timeout", "max_retries") if config.get(k) is not None}

    @staticmethod
    def _create_ollama(**config) -> BaseChatModel:
        try:
            from langchain_ollama import ChatOllama
        except ImportError:
            raise ImportError(
                "langchain-ollama package is required for Ollama chat models. "
                "Install it with: pip install langchain-ollama"
            )

        return ChatOllama(
            model=config.get("model", "qwen2.5:3b"),
            temperature=config.get("temperature", 0.7),
            base_url=config.get("base_url"),
            # Ollama's small default context would silently cut off retrieved text.
            num_ctx=config.get("num_ctx", 8192),
            client_kwargs={"timeout": config.get("timeout")},
        )

    @staticmethod
    def _create_google(**config) -> BaseChatModel:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError:
            raise ImportError(
                "langchain-google-genai package is required for Google chat models. "
                "Install it with: pip install langchain-google-genai"
            )

        google_api_key = config.get("google_api_key")
        if not google_api_key:
            raise ValueError(
                "google_api_key is required for Google chat models. "
                "Provide it in the config or set GOOGLE_API_KEY environment variable."
            )

        model = config.get("model", "gemini-2.5-flash-lite")
        temperature = config.get("temperature", 0.7)

        return ChatGoogleGenerativeAI(
            model=model,
            temperature=temperature,
            google_api_key=google_api_key,
            **ResponseProvider._limits(config),
        )

    @staticmethod
    def _create_openai(**config) -> BaseChatModel:
        try:
            from langchain_openai import ChatOpenAI
        except ImportError:
            raise ImportError(
                "langchain-openai package is required for OpenAI chat models. "
                "Install it with: pip install langchain-openai"
            )

        openai_api_key = config.get("openai_api_key")
        if not openai_api_key:
            raise ValueError(
                "openai_api_key is required for OpenAI chat models. "
                "Provide it in the config or set OPENAI_API_KEY environment variable."
            )

        model = config.get("model", "gpt-3.5-turbo")
        temperature = config.get("temperature", 0.7)

        return ChatOpenAI(
            model=model,
            temperature=temperature,
            openai_api_key=openai_api_key,
            **ResponseProvider._limits(config),
        )

    @staticmethod
    def _create_anthropic(**config) -> BaseChatModel:
        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError:
            raise ImportError(
                "langchain-anthropic package is required for Anthropic chat models. "
                "Install it with: pip install langchain-anthropic"
            )

        anthropic_api_key = config.get("anthropic_api_key")
        if not anthropic_api_key:
            raise ValueError(
                "anthropic_api_key is required for Anthropic chat models. "
                "Provide it in the config or set ANTHROPIC_API_KEY environment variable."
            )

        model = config.get("model", "claude-3-sonnet-20240229")
        temperature = config.get("temperature", 0.7)

        return ChatAnthropic(
            model=model,
            temperature=temperature,
            anthropic_api_key=anthropic_api_key,
            **ResponseProvider._limits(config),
        )

    @staticmethod
    def _create_mistral(**config) -> BaseChatModel:
        try:
            from langchain_mistralai import ChatMistralAI
        except ImportError:
            raise ImportError(
                "langchain-mistralai package is required for Mistral chat models. "
                "Install it with: pip install langchain-mistralai"
            )

        mistral_api_key = config.get("mistral_api_key")
        if not mistral_api_key:
            raise ValueError(
                "mistral_api_key is required for Mistral chat models. "
                "Provide it in the config or set MISTRAL_API_KEY environment variable."
            )

        model = config.get("model", "mistral-small-latest")
        temperature = config.get("temperature", 0.7)

        return ChatMistralAI(
            model=model,
            temperature=temperature,
            mistral_api_key=mistral_api_key,
            **ResponseProvider._limits(config),
        )

    @staticmethod
    def _create_huggingface(**config) -> BaseChatModel:
        try:
            from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
        except ImportError:
            raise ImportError(
                "langchain-huggingface package is required for HuggingFace chat models. "
                "Install it with: pip install langchain-huggingface"
            )

        repo_id = config.get("repo_id")
        if not repo_id:
            raise ValueError(
                "repo_id is required for HuggingFace chat models. "
                "Provide a model repository ID (e.g., 'microsoft/Phi-3-mini-4k-instruct')."
            )

        task = config.get("task", "text-generation")
        max_new_tokens = config.get("max_new_tokens", 512)
        huggingfacehub_api_token = config.get("huggingfacehub_api_token")

        endpoint_kwargs = {
            "repo_id": repo_id,
            "task": task,
            "max_new_tokens": max_new_tokens,
        }

        if huggingfacehub_api_token:
            endpoint_kwargs["huggingfacehub_api_token"] = huggingfacehub_api_token

        llm = HuggingFaceEndpoint(**endpoint_kwargs)
        return ChatHuggingFace(llm=llm)

    @staticmethod
    def _create_zhipuai(**config) -> BaseChatModel:
        try:
            from langchain_community.chat_models import ChatZhipuAI
        except ImportError:
            raise ImportError(
                "langchain-community package is required for Zhipu AI chat models. "
                "Install it with: pip install langchain-community"
            )

        zhipuai_api_key = config.get("zhipuai_api_key")
        if not zhipuai_api_key:
            raise ValueError(
                "zhipuai_api_key is required for Zhipu AI chat models. "
                "Provide it in the config or set ZHIPUAI_API_KEY environment variable."
            )

        model = config.get("model", "glm-4-flash")
        temperature = config.get("temperature", 0.5)

        return ChatZhipuAI(
            model=model,
            temperature=temperature,
            api_key=zhipuai_api_key,
        )
