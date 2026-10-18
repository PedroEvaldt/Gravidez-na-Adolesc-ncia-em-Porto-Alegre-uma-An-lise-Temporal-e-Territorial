-- Montar sql/ddl em /docker-entrypoint-initdb.d substitui o script da imagem
-- que criaria o PostGIS, então a extensão é criada aqui.
CREATE EXTENSION IF NOT EXISTS postgis;
