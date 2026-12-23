FROM python:3.12-slim

# Минимальные привилегии: работа под непривилегированным пользователем
RUN useradd -m -s /bin/bash operator
WORKDIR /lab
COPY lab/ /lab/
RUN chown -R operator:operator /lab
USER operator

CMD ["/bin/bash"]
