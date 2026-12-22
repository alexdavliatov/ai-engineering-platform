FROM docker.io/library/postgres:16

# The upstream entrypoint only needs gosu when starting as root.
# Keep the PostgreSQL 16 data format and start unprivileged from the outset.
RUN rm /usr/local/bin/gosu
USER postgres
