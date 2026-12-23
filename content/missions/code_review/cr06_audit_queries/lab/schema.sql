CREATE TABLE events(id INTEGER PRIMARY KEY, ip TEXT, ts TEXT);
-- BUG 1: отсутствует индекс idx_events_ip на events(ip)
