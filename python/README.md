<!-- # Pertemuan 25-26 Load Balancing (Materi 21) -->

cara jalankannya:
<!-- Roundrobin -->
docker exec -it worker1 python3 app/roundrobin/worker.py
docker exec -it worker2 python3 app/roundrobin/worker.py
docker exec -it worker3 python3 app/roundrobin/worker.py

docker exec -it proxy python3 app/roundrobin/proxy.py

docker exec -it client python3 app/roundrobin/client.py

<!-- leastload -->



<!-- belum berhasil dijalankan (erorr) -->