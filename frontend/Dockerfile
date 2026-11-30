FROM caddy:2.10.2-alpine

COPY *.html /srv/
COPY css /srv/css
COPY js /srv/js
COPY img /srv/img
COPY vendor /srv/vendor
COPY villa /srv/villa
COPY Caddyfile /etc/caddy/Caddyfile
COPY --chmod=755 docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN mkdir -p /run/atelier/js

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]
