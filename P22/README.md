#19 Distributed Transaction (Pertemuan 22)

Langkah-langkah jalankannya
1. docker compose up -d --build coordinator participant1 participant2

2. docker exec -it participant1 python3 app/participant.py 1

3. docker exec -it participant2 python3 app/participant.py 2

4. docker exec -it coordinator python3 app/commit.py

5. docker exec -it coordinator python3 app/abort.py

6. docker exec -it coordinator python3 app/saga.py

<!-- Belum dijalankan -->