# BBM453 - P2P Dosya Paylaşım Sistemi (Python)

Bu repository, BBM453 Network Laboratory dersi için Python'da socket ve threading kütüphaneleri kullanılarak geliştirilmiş bir P2P dosya paylaşım sistemi projesini içerir.

Sistem, dosyaların konumunu (hangi peer'de olduğunu) izleyen bir Merkezi Sunucu (Central Server) ve dosyaları birbirleri arasında doğrudan paylaştıran Eş'lerden (Peer) oluşur.

## Repository İçeriği

```
P2PFileSharing/
└── src/
    ├── P2PFileSharingServer.py  (Merkezi Sunucu uygulaması)
    └── P2PFileSharingPeer.py    (Peer uygulaması)
```

## 🚀 Testin Çalıştırılması

Projenin tam senaryosunu test etmek için, kullanıcıların src klasörünün yanına kendi test ortamlarını (test_env klasörünü) oluşturmaları gerekmektedir. Bu test, 4 adet ayrı terminal penceresi gerektirir.

### Adım 1: Test Ortamının Oluşturulması (test_env)

Testin çalışması için projenizin kök dizininde (src klasörünün yanında) bir test_env klasörü oluşturmanız gerekmektedir.

Gerekli son klasör yapısı şu şekilde görünmelidir:

```
P2PFileSharing/
├── src/
│   ├── P2PFileSharingServer.py
│   └── P2PFileSharingPeer.py
└── test_env/
    ├── peer1-repo/
    │   ├── a.dat
    │   ├── b.dat
    │   ├── c.dat
    │   └── d.dat
    ├── peer2-repo/
    │   ├── c.dat
    │   ├── d.dat
    │   ├── e.dat
    │   └── f.dat
    ├── peer3-repo/
    │   ├── e.dat
    │   ├── f.dat
    │   ├── g.dat
    │   └── h.dat
    ├── peer1-schedule.txt
    ├── peer2-schedule.txt
    └── peer3-schedule.txt
```

#### A. schedule.txt Dosyalarının Oluşturulması

test_env klasörü içinde 3 adet schedule dosyası oluşturun:

**peer1-schedule.txt:**

```
wait 10000
e.dat:00104857600
f.dat:00209715200
g.dat:00104857600
h.dat:00209715200
```

**peer2-schedule.txt:**

```
wait 10000
a.dat:00104857600
b.dat:00209715200
g.dat:00104857600
h.dat:00209715200
```

**peer3-schedule.txt:**

```
wait 10000
a.dat:00104857600
b.dat:00209715200
c.dat:00104857600
d.dat:00209715200
```

(Not: wait 10000 komutu (10 saniye), 3 peer'i de manuel olarak başlatabilmek için yeterli zamanı sağlar.)

#### B. .dat Dosyalarının (Başlangıç Repoları) Oluşturulması

peer1-repo, peer2-repo, peer3-repo klasörlerini ve içlerindeki (içi boş) .dat dosyalarını oluşturmanız gerekmektedir. Bu dosyaların içerikleri önemli değildir, sadece belirtilen boyutlarda olmaları yeterlidir.

İşletim sisteminize göre aşağıdaki komutları kullanabilirsiniz.

##### macOS / Linux (Terminal)

Bu komutları test_env klasörünün içindeyken çalıştırın:

```bash
# Repo klasörlerini oluştur
mkdir -p peer1-repo peer2-repo peer3-repo

# Peer 1'in dosyaları
truncate -s 104857600 peer1-repo/a.dat
truncate -s 209715200 peer1-repo/b.dat
truncate -s 104857600 peer1-repo/c.dat
truncate -s 209715200 peer1-repo/d.dat

# Peer 2'nin dosyaları
truncate -s 104857600 peer2-repo/c.dat
truncate -s 209715200 peer2-repo/d.dat
truncate -s 104857600 peer2-repo/e.dat
truncate -s 209715200 peer2-repo/f.dat

# Peer 3'ün dosyaları
truncate -s 104857600 peer3-repo/e.dat
truncate -s 209715200 peer3-repo/f.dat
truncate -s 104857600 peer3-repo/g.dat
truncate -s 209715200 peer3-repo/h.dat
```

##### Windows (Komut İstemi - CMD)

Bu komutları test_env klasörünün içindeyken çalıştırın:

```cmd
:: Repo klasörlerini oluştur
mkdir peer1-repo
mkdir peer2-repo
mkdir peer3-repo

:: Peer 1'in dosyaları
fsutil file createnew peer1-repo\a.dat 104857600
fsutil file createnew peer1-repo\b.dat 209715200
fsutil file createnew peer1-repo\c.dat 104857600
fsutil file createnew peer1-repo\d.dat 209715200

:: Peer 2'nin dosyaları
fsutil file createnew peer2-repo\c.dat 104857600
fsutil file createnew peer2-repo\d.dat 209715200
fsutil file createnew peer2-repo\e.dat 104857600
fsutil file createnew peer2-repo\f.dat 209715200

:: Peer 3'ün dosyaları
fsutil file createnew peer3-repo\e.dat 104857600
fsutil file createnew peer3-repo\f.dat 209715200
fsutil file createnew peer3-repo\g.dat 104857600
fsutil file createnew peer3-repo\h.dat 209715200
```

### Adım 2: 4 Terminalde Sistemi Başlatma

Tüm test ortamı dosyaları hazır olduğunda, 4 adet terminal penceresi açın.

#### Terminal 1 (Sunucu)

Dizin: `src/`
Komut: (Port numarasını dilediğiniz gibi değiştirebilirsiniz)

```bash
python3 P2PFileSharingServer.py 9999
```

#### Terminal 2, 3 ve 4 (Peer'ler)

Dizin: Bu 3 terminalin de `test_env/` dizininde olması gerekmektedir.
Komut: 10 saniyelik bekleme süresi içinde 3 peer'i de art arda başlatın:

Terminal 2 (Peer 1):

```bash
python3 ../src/P2PFileSharingPeer.py localhost:9999 peer1-repo peer1-schedule.txt
```

Terminal 3 (Peer 2):

```bash
python3 ../src/P2PFileSharingPeer.py localhost:9999 peer2-repo peer2-schedule.txt
```

Terminal 4 (Peer 3):

```bash
python3 ../src/P2PFileSharingPeer.py localhost:9999 peer3-repo peer3-schedule.txt
```

### Adım 3: Sonuçların Doğrulanması

Testin başarıyla tamamlandığını doğrulamak için:

- **done Dosyaları**: test_env/ klasörünün içinde 3 adet done dosyasının oluştuğunu kontrol edin.
- **Dosya Kontrolü**: peer1-repo, peer2-repo ve peer3-repo klasörlerinin her birinin artık 8 dosyanın tamamını (a.dat'tan h.dat'a kadar) içerdiğini `ls` veya `dir` komutları ile doğrulayın.
