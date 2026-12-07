#18 Event-Driven Architecture & Message Brokers (Pertemuan 21)

Langkah-langkah:
1. docker compose up -d --build topic publisher subscriber

2. siapkan 4 terminal (CMD) (1 topic, 1 publisher, 2 subscriber)

3. jalankan topik terlebih dahulu (untuk mempratekkan Decoupling)
    docker exec -it topic python3 app/topic.py

4. jalankan publisher 
    docker exec -it publisher python3 app/publisher.py

5. jalankan subscriber (order)
    docker exec -it subscriber python3 app/subscriber-order.py

6. jalankan subsciber (payment)
    docker exec -it subscriber python3 app/subscriber-payment.py

(belum dijalankan)