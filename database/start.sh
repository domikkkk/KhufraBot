docker run -d \
  --name ikariam-db \
  -p 1566:1521 \
  -e ORACLE_PWD=ikariam \
  -e TZ=Europe/Warsaw \
  container-registry.oracle.com/database/free:latest