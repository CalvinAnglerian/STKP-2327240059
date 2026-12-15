<!-- # Pertemuan 25-26 System Scalability (Materi 22) -->

<!-- cara jalankannya -->
docker exec -it proxy python3 app/autoscaleout/proxy.py

docker exec -it worker1 python3 app/autoscaleout/worker.py worker1
docker exec -it worker2 python3 app/autoscaleout/worker.py worker2
docker exec -it worker3 python3 app/autoscaleout/worker.py worker3

docker exec -it client python3 app/autoscaleout/client.py 4