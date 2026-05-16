FROM nginx:alpine

# Copy index.html to a template location
COPY index.html /etc/nginx/templates/index.html.template

# Default backend URL (can be overridden at runtime)
ENV BACKEND_URL=http://localhost:8080

# Use a startup script to replace the variable and start nginx
RUN echo '#!/bin/sh' > /docker-entrypoint.d/40-replace-env-vars.sh && \
    echo 'envsubst "\$BACKEND_URL" < /etc/nginx/templates/index.html.template > /usr/share/nginx/html/index.html' >> /docker-entrypoint.d/40-replace-env-vars.sh && \
    chmod +x /docker-entrypoint.d/40-replace-env-vars.sh

EXPOSE 80
