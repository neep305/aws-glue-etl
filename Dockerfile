FROM amazon/aws-glue-libs:glue_libs_4.0.0_image_01

# Install uv for Python dependency management
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set working directory
WORKDIR /workspace

# Install system dependencies
USER root
RUN yum install -y git vim && \
    yum clean all

# Configure uv to use system Python
ENV UV_SYSTEM_PYTHON=1

# Copy dependency files
COPY pyproject.toml ./

# Install dependencies using uv
RUN uv pip install -e .

# Set up Jupyter for interactive development (optional)
RUN uv pip install jupyter notebook

# Keep container running
ENTRYPOINT []
CMD ["/bin/bash", "-c", "while true; do sleep 3600; done"]
