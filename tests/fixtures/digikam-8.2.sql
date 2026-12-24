PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;
CREATE TABLE AlbumRoots
                    (id INTEGER PRIMARY KEY,
                    label TEXT,
                    status INTEGER NOT NULL,
                    type INTEGER NOT NULL,
                    identifier TEXT,
                    specificPath TEXT,
                    caseSensitivity INTEGER,
                    UNIQUE(identifier, specificPath));
INSERT INTO AlbumRoots VALUES(1,'Pics',0,1,'volumeid:?path=/home/test/pics&fileuuid=45cf98d1-5bb2-4c3c-8c51-8a3f5a3cb1c5','/',2);
CREATE TABLE Albums
                    (id INTEGER PRIMARY KEY,
                    albumRoot INTEGER NOT NULL,
                    relativePath TEXT NOT NULL,
                    date DATE,
                    caption TEXT,
                    collection TEXT,
                    icon INTEGER,
                    modificationDate DATETIME,
                    UNIQUE(albumRoot, relativePath));
INSERT INTO Albums VALUES(1,1,'/','2026-12-24',NULL,NULL,NULL,'2026-12-24T13:21:01.098');
INSERT INTO Albums VALUES(2,1,'/Album1','2010-01-12',NULL,NULL,NULL,'2026-12-24T13:19:25.944');
INSERT INTO Albums VALUES(3,1,'/Album2','2011-02-12',NULL,NULL,NULL,'2026-12-24T13:19:26.196');
CREATE TABLE Images
                    (id INTEGER PRIMARY KEY,
                    album INTEGER,
                    name TEXT NOT NULL,
                    status INTEGER NOT NULL,
                    category INTEGER NOT NULL,
                    modificationDate DATETIME,
                    fileSize INTEGER,
                    uniqueHash TEXT,
                    manualOrder INTEGER,
                    UNIQUE (album, name));
INSERT INTO Images VALUES(1,2,'img000.jpg',1,1,'2026-12-24T13:19:25.940',7826,'51e2e60f0343061e3e99f827018d5e90',NULL);
INSERT INTO Images VALUES(2,2,'img002.jpg',1,1,'2026-12-24T13:19:25.928',9147,'bc00f68bc9095352936c6b484d9dde1c',NULL);
INSERT INTO Images VALUES(3,2,'img004.jpg',1,1,'2026-12-24T13:19:25.876',7825,'f18b3b0d5d883dc9dde44be4897a531c',NULL);
INSERT INTO Images VALUES(4,2,'img006.jpg',1,1,'2026-12-24T13:19:25.776',9147,'6402e7526825f99a519e8d0eda21e45b',NULL);
INSERT INTO Images VALUES(5,2,'img008.jpg',1,1,'2026-12-24T13:19:25.796',7825,'a6d87a0162770e8dab3af6dee30f283c',NULL);
INSERT INTO Images VALUES(6,2,'img010.jpg',1,1,'2026-12-24T13:19:25.736',9144,'cd19e00d9290e2113e24d4578f0ee7a4',NULL);
INSERT INTO Images VALUES(7,2,'img012.jpg',1,1,'2026-12-24T13:19:25.816',7825,'0b09ed609681f8b3385f3a2524b5d11b',NULL);
INSERT INTO Images VALUES(8,2,'img014.jpg',1,1,'2026-12-24T13:19:25.756',9147,'7ae23ace79eb649cf52bfd4b25fa6f19',NULL);
INSERT INTO Images VALUES(9,2,'img016.jpg',1,1,'2026-12-24T13:19:25.836',7825,'4f6efe8c2c048d2be68395e48985ceb3',NULL);
INSERT INTO Images VALUES(10,2,'img018.jpg',1,1,'2026-12-24T13:19:25.892',9150,'68ed0821e356346a7463069197163243',NULL);
INSERT INTO Images VALUES(11,2,'img020.jpg',1,1,'2026-12-24T13:19:25.908',7824,'a159ce93eaa4ca8efdc3d5b765158794',NULL);
INSERT INTO Images VALUES(12,2,'img022.jpg',1,1,'2026-12-24T13:19:25.856',9144,'69c223237e5417a8f3e2b92493e0b6c2',NULL);
INSERT INTO Images VALUES(13,3,'img001.jpg',1,1,'2026-12-24T13:19:26.104',8896,'0045a429139bfa2b4f2427921c3d0086',NULL);
INSERT INTO Images VALUES(14,3,'img003.jpg',1,1,'2026-12-24T13:19:26.172',9660,'01a79af366a29b3390ee89a61372e519',NULL);
INSERT INTO Images VALUES(15,3,'img005.jpg',1,1,'2026-12-24T13:19:25.984',8898,'78671e470ad8fcb1417bc74a6a6fccfa',NULL);
INSERT INTO Images VALUES(16,3,'img007.jpg',1,1,'2026-12-24T13:19:26.016',9663,'e532893875354a8bfe50bccab09882e8',NULL);
INSERT INTO Images VALUES(17,3,'img009.jpg',1,1,'2026-12-24T13:19:26.128',8895,'40d90540d4488cc9ee8670727854aeb4',NULL);
INSERT INTO Images VALUES(18,3,'img011.jpg',1,1,'2026-12-24T13:19:26.196',9660,'a539f7276c0dfe4138921a804f913c6b',NULL);
INSERT INTO Images VALUES(19,3,'img013.jpg',1,1,'2026-12-24T13:19:26.040',8895,'007500144da3376191165eb3920f9606',NULL);
INSERT INTO Images VALUES(20,3,'img015.jpg',1,1,'2026-12-24T13:19:26.080',9660,'88f97806f9d849befd8bd5e940ab6d2f',NULL);
INSERT INTO Images VALUES(21,3,'img017.jpg',1,1,'2026-12-24T13:19:26.148',8892,'da6d88928f08367b59663f581aab43fa',NULL);
INSERT INTO Images VALUES(22,3,'img019.jpg',1,1,'2026-12-24T13:19:25.960',9656,'1150e7cd6bc66985a22ffcf012a20545',NULL);
INSERT INTO Images VALUES(23,3,'img021.jpg',1,1,'2026-12-24T13:19:26.000',8894,'0cbbf19f5597ec2c294d28bae592fa1e',NULL);
INSERT INTO Images VALUES(24,3,'img023.jpg',1,1,'2026-12-24T13:19:26.060',9663,'b8eba46a34597eb40dcae6e750fc21d7',NULL);
CREATE TABLE ImageInformation
                    (imageid INTEGER PRIMARY KEY,
                    rating INTEGER,
                    creationDate DATETIME,
                    digitizationDate DATETIME,
                    orientation INTEGER,
                    width INTEGER,
                    height INTEGER,
                    format TEXT,
                    colorDepth INTEGER,
                    colorModel INTEGER);
INSERT INTO ImageInformation VALUES(1,0,'2010-01-12T10:30:00.000','2010-01-12T10:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(2,2,'2012-03-12T12:30:00.000','2012-03-12T12:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(3,4,'2014-05-12T14:30:00.000','2014-05-12T14:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(4,0,'2016-07-12T16:30:00.000','2016-07-12T16:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(5,2,'2018-09-12T18:30:00.000','2018-09-12T18:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(6,4,'2020-02-12T10:30:00.000','2020-02-12T10:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(7,0,'2010-04-12T12:30:00.000','2010-04-12T12:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(8,2,'2012-06-12T14:30:00.000','2012-06-12T14:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(9,4,'2014-08-12T16:30:00.000','2014-08-12T16:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(10,0,'2016-01-12T18:30:00.000','2016-01-12T18:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(11,2,'2018-03-12T10:30:00.000','2018-03-12T10:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(12,4,'2020-05-12T12:30:00.000','2020-05-12T12:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(13,1,'2011-02-12T11:30:00.000','2011-02-12T11:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(14,3,'2013-04-12T13:30:00.000','2013-04-12T13:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(15,5,'2015-06-12T15:30:00.000','2015-06-12T15:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(16,1,'2017-08-12T17:30:00.000','2017-08-12T17:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(17,3,'2019-01-12T19:30:00.000','2019-01-12T19:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(18,5,'2021-03-12T11:30:00.000','2021-03-12T11:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(19,1,'2011-05-12T13:30:00.000','2011-05-12T13:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(20,3,'2013-07-12T15:30:00.000','2013-07-12T15:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(21,5,'2015-09-12T17:30:00.000','2015-09-12T17:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(22,1,'2017-02-12T19:30:00.000','2017-02-12T19:30:00.000',0,600,400,'JPG',8,5);
INSERT INTO ImageInformation VALUES(23,3,'2019-04-12T11:30:00.000','2019-04-12T11:30:00.000',0,400,600,'JPG',8,5);
INSERT INTO ImageInformation VALUES(24,5,'2021-06-12T13:30:00.000','2021-06-12T13:30:00.000',0,600,400,'JPG',8,5);
CREATE TABLE ImageMetadata
                    (imageid INTEGER PRIMARY KEY,
                    make TEXT,
                    model TEXT,
                    lens TEXT,
                    aperture REAL,
                    focalLength REAL,
                    focalLength35 REAL,
                    exposureTime REAL,
                    exposureProgram INTEGER,
                    exposureMode INTEGER,
                    sensitivity INTEGER,
                    flash INTEGER,
                    whiteBalance INTEGER,
                    whiteBalanceColorTemperature INTEGER,
                    meteringMode INTEGER,
                    subjectDistance REAL,
                    subjectDistanceCategory INTEGER);
INSERT INTO ImageMetadata VALUES(1,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(2,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(3,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(4,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(5,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(6,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(7,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(8,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(9,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(10,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(11,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(12,'Canon','Canon EOS R6','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(13,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(14,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(15,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(16,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(17,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(18,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(19,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(20,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(21,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(22,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',4.0,50.0,50.0,0.5,NULL,NULL,400,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(23,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',2.79999999999999982,24.0,24.0,0.0100000000000000002,NULL,NULL,100,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImageMetadata VALUES(24,'Canon','Canon EOS 80D','RF24-105mm F4 L IS USM',5.59999999999999964,105.0,105.0,0.00100000000000000002,NULL,NULL,3200,NULL,NULL,NULL,NULL,NULL,NULL);
CREATE TABLE VideoMetadata
                    (imageid INTEGER PRIMARY KEY,
                    aspectRatio TEXT,
                    audioBitRate TEXT,
                    audioChannelType TEXT,
                    audioCompressor TEXT,
                    duration TEXT,
                    frameRate TEXT,
                    exposureProgram INTEGER,
                    videoCodec TEXT);
CREATE TABLE ImagePositions
                    (imageid INTEGER PRIMARY KEY,
                    latitude TEXT,
                    latitudeNumber REAL,
                    longitude TEXT,
                    longitudeNumber REAL,
                    altitude REAL,
                    orientation REAL,
                    tilt REAL,
                    roll REAL,
                    accuracy REAL,
                    description TEXT);
INSERT INTO ImagePositions VALUES(13,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(14,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(15,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(16,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(17,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(18,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(19,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(20,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(21,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(22,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(23,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO ImagePositions VALUES(24,'52,30.00000000N',52.5,'13,24.00000000E',13.4000000000000003,NULL,NULL,NULL,NULL,NULL,NULL);
CREATE TABLE ImageComments
                    (id INTEGER PRIMARY KEY,
                    imageid INTEGER,
                    type INTEGER,
                    language TEXT,
                    author TEXT,
                    date DATETIME,
                    comment TEXT,
                    UNIQUE(imageid, type, language, author));
CREATE TABLE ImageCopyright
                    (id INTEGER PRIMARY KEY,
                    imageid INTEGER,
                    property TEXT,
                    value TEXT,
                    extraValue TEXT,
                    UNIQUE(imageid, property, value, extraValue));
CREATE TABLE Tags
                    (id INTEGER PRIMARY KEY,
                    pid INTEGER,
                    name TEXT NOT NULL,
                    icon INTEGER,
                    iconkde TEXT,
                    UNIQUE (name, pid));
INSERT INTO Tags VALUES(1,0,'_Digikam_Internal_Tags_',NULL,NULL);
INSERT INTO Tags VALUES(2,1,'Current Version',NULL,NULL);
INSERT INTO Tags VALUES(3,1,'Version Always Visible',NULL,NULL);
INSERT INTO Tags VALUES(4,0,'People',NULL,NULL);
INSERT INTO Tags VALUES(5,4,'Unknown',NULL,NULL);
INSERT INTO Tags VALUES(6,4,'Ignored',NULL,NULL);
INSERT INTO Tags VALUES(7,4,'Unconfirmed',NULL,NULL);
INSERT INTO Tags VALUES(8,0,'Familie',NULL,NULL);
INSERT INTO Tags VALUES(9,1,'Color Label None',NULL,NULL);
INSERT INTO Tags VALUES(10,1,'Color Label Red',NULL,NULL);
INSERT INTO Tags VALUES(11,1,'Color Label Orange',NULL,NULL);
INSERT INTO Tags VALUES(12,1,'Color Label Yellow',NULL,NULL);
INSERT INTO Tags VALUES(13,1,'Color Label Green',NULL,NULL);
INSERT INTO Tags VALUES(14,1,'Color Label Blue',NULL,NULL);
INSERT INTO Tags VALUES(15,1,'Color Label Magenta',NULL,NULL);
INSERT INTO Tags VALUES(16,1,'Color Label Gray',NULL,NULL);
INSERT INTO Tags VALUES(17,1,'Color Label Black',NULL,NULL);
INSERT INTO Tags VALUES(18,1,'Color Label White',NULL,NULL);
INSERT INTO Tags VALUES(19,1,'Pick Label None',NULL,NULL);
INSERT INTO Tags VALUES(20,1,'Pick Label Rejected',NULL,NULL);
INSERT INTO Tags VALUES(21,1,'Pick Label Pending',NULL,NULL);
INSERT INTO Tags VALUES(22,1,'Pick Label Accepted',NULL,NULL);
INSERT INTO Tags VALUES(23,4,'Bob Unverknüpft',NULL,NULL);
INSERT INTO Tags VALUES(24,4,'Janice Ann Adams',NULL,NULL);
INSERT INTO Tags VALUES(25,4,'Alice Perkins',NULL,NULL);
INSERT INTO Tags VALUES(26,4,'Edwin Michael Smith',NULL,NULL);
INSERT INTO Tags VALUES(27,0,'Reise',NULL,NULL);
INSERT INTO Tags VALUES(28,27,'Berlin',NULL,NULL);
INSERT INTO Tags VALUES(29,1,'Need Resolving History',NULL,NULL);
INSERT INTO Tags VALUES(30,1,'Need Tagging History Graph',NULL,NULL);
CREATE TABLE TagsTree
                    (id INTEGER NOT NULL,
                    pid INTEGER NOT NULL,
                    UNIQUE (id, pid));
INSERT INTO TagsTree VALUES(1,0);
INSERT INTO TagsTree VALUES(2,0);
INSERT INTO TagsTree VALUES(2,1);
INSERT INTO TagsTree VALUES(3,0);
INSERT INTO TagsTree VALUES(3,1);
INSERT INTO TagsTree VALUES(4,0);
INSERT INTO TagsTree VALUES(5,0);
INSERT INTO TagsTree VALUES(5,4);
INSERT INTO TagsTree VALUES(6,0);
INSERT INTO TagsTree VALUES(6,4);
INSERT INTO TagsTree VALUES(7,0);
INSERT INTO TagsTree VALUES(7,4);
INSERT INTO TagsTree VALUES(8,0);
INSERT INTO TagsTree VALUES(9,0);
INSERT INTO TagsTree VALUES(9,1);
INSERT INTO TagsTree VALUES(10,0);
INSERT INTO TagsTree VALUES(10,1);
INSERT INTO TagsTree VALUES(11,0);
INSERT INTO TagsTree VALUES(11,1);
INSERT INTO TagsTree VALUES(12,0);
INSERT INTO TagsTree VALUES(12,1);
INSERT INTO TagsTree VALUES(13,0);
INSERT INTO TagsTree VALUES(13,1);
INSERT INTO TagsTree VALUES(14,0);
INSERT INTO TagsTree VALUES(14,1);
INSERT INTO TagsTree VALUES(15,0);
INSERT INTO TagsTree VALUES(15,1);
INSERT INTO TagsTree VALUES(16,0);
INSERT INTO TagsTree VALUES(16,1);
INSERT INTO TagsTree VALUES(17,0);
INSERT INTO TagsTree VALUES(17,1);
INSERT INTO TagsTree VALUES(18,0);
INSERT INTO TagsTree VALUES(18,1);
INSERT INTO TagsTree VALUES(19,0);
INSERT INTO TagsTree VALUES(19,1);
INSERT INTO TagsTree VALUES(20,0);
INSERT INTO TagsTree VALUES(20,1);
INSERT INTO TagsTree VALUES(21,0);
INSERT INTO TagsTree VALUES(21,1);
INSERT INTO TagsTree VALUES(22,0);
INSERT INTO TagsTree VALUES(22,1);
INSERT INTO TagsTree VALUES(23,0);
INSERT INTO TagsTree VALUES(23,4);
INSERT INTO TagsTree VALUES(24,0);
INSERT INTO TagsTree VALUES(24,4);
INSERT INTO TagsTree VALUES(25,0);
INSERT INTO TagsTree VALUES(25,4);
INSERT INTO TagsTree VALUES(26,0);
INSERT INTO TagsTree VALUES(26,4);
INSERT INTO TagsTree VALUES(27,0);
INSERT INTO TagsTree VALUES(28,0);
INSERT INTO TagsTree VALUES(28,27);
INSERT INTO TagsTree VALUES(29,0);
INSERT INTO TagsTree VALUES(29,1);
INSERT INTO TagsTree VALUES(30,0);
INSERT INTO TagsTree VALUES(30,1);
CREATE TABLE ImageTags
                    (imageid INTEGER NOT NULL,
                    tagid INTEGER NOT NULL,
                    UNIQUE (imageid, tagid));
INSERT INTO ImageTags VALUES(1,8);
INSERT INTO ImageTags VALUES(2,8);
INSERT INTO ImageTags VALUES(2,23);
INSERT INTO ImageTags VALUES(2,24);
INSERT INTO ImageTags VALUES(3,8);
INSERT INTO ImageTags VALUES(4,8);
INSERT INTO ImageTags VALUES(4,23);
INSERT INTO ImageTags VALUES(4,24);
INSERT INTO ImageTags VALUES(5,8);
INSERT INTO ImageTags VALUES(6,8);
INSERT INTO ImageTags VALUES(6,25);
INSERT INTO ImageTags VALUES(6,23);
INSERT INTO ImageTags VALUES(7,8);
INSERT INTO ImageTags VALUES(8,8);
INSERT INTO ImageTags VALUES(8,25);
INSERT INTO ImageTags VALUES(8,26);
INSERT INTO ImageTags VALUES(9,8);
INSERT INTO ImageTags VALUES(10,8);
INSERT INTO ImageTags VALUES(10,26);
INSERT INTO ImageTags VALUES(10,24);
INSERT INTO ImageTags VALUES(11,8);
INSERT INTO ImageTags VALUES(12,8);
INSERT INTO ImageTags VALUES(12,25);
INSERT INTO ImageTags VALUES(12,23);
INSERT INTO ImageTags VALUES(13,28);
INSERT INTO ImageTags VALUES(13,24);
INSERT INTO ImageTags VALUES(14,28);
INSERT INTO ImageTags VALUES(14,25);
INSERT INTO ImageTags VALUES(14,23);
INSERT INTO ImageTags VALUES(14,26);
INSERT INTO ImageTags VALUES(15,28);
INSERT INTO ImageTags VALUES(15,26);
INSERT INTO ImageTags VALUES(16,28);
INSERT INTO ImageTags VALUES(16,23);
INSERT INTO ImageTags VALUES(16,26);
INSERT INTO ImageTags VALUES(16,24);
INSERT INTO ImageTags VALUES(17,28);
INSERT INTO ImageTags VALUES(17,23);
INSERT INTO ImageTags VALUES(18,28);
INSERT INTO ImageTags VALUES(18,25);
INSERT INTO ImageTags VALUES(18,26);
INSERT INTO ImageTags VALUES(18,24);
INSERT INTO ImageTags VALUES(19,28);
INSERT INTO ImageTags VALUES(19,23);
INSERT INTO ImageTags VALUES(20,28);
INSERT INTO ImageTags VALUES(20,25);
INSERT INTO ImageTags VALUES(20,23);
INSERT INTO ImageTags VALUES(20,26);
INSERT INTO ImageTags VALUES(21,28);
INSERT INTO ImageTags VALUES(21,25);
INSERT INTO ImageTags VALUES(22,28);
INSERT INTO ImageTags VALUES(22,25);
INSERT INTO ImageTags VALUES(22,23);
INSERT INTO ImageTags VALUES(22,24);
INSERT INTO ImageTags VALUES(23,28);
INSERT INTO ImageTags VALUES(23,23);
INSERT INTO ImageTags VALUES(24,28);
INSERT INTO ImageTags VALUES(24,23);
INSERT INTO ImageTags VALUES(24,26);
INSERT INTO ImageTags VALUES(24,24);
CREATE TABLE ImageProperties
                    (imageid  INTEGER NOT NULL,
                    property TEXT NOT NULL,
                    value    TEXT NOT NULL,
                    UNIQUE (imageid, property));
CREATE TABLE Searches
                    (id INTEGER PRIMARY KEY,
                    type INTEGER,
                    name TEXT NOT NULL,
                    query TEXT NOT NULL);
CREATE TABLE DownloadHistory
                    (id  INTEGER PRIMARY KEY,
                    identifier TEXT,
                    filename TEXT,
                    filesize INTEGER,
                    filedate DATETIME,
                    UNIQUE(identifier, filename, filesize, filedate));
CREATE TABLE Settings
                    (keyword TEXT NOT NULL UNIQUE,
                    value TEXT);
INSERT INTO Settings VALUES('preAlpha010Update1','true');
INSERT INTO Settings VALUES('preAlpha010Update2','true');
INSERT INTO Settings VALUES('preAlpha010Update3','true');
INSERT INTO Settings VALUES('beta010Update1','true');
INSERT INTO Settings VALUES('beta010Update2','true');
INSERT INTO Settings VALUES('uniqueHashVersion','2');
INSERT INTO Settings VALUES('databaseImageFormats','jpg;jpeg;jpe;mpo;jp2;j2k;jpx;jpc;pgx;tif;tiff;png;eps;fit;fts;fits;gif;xbm;xpm;ppm;pbm;pgm;pnm;pic;cur ;ico;icns;pgf;bmp;pcx;tga;sgi;rgb;rgba;bw;heic;heif;hif;jxl;avif;wbmp;webp;xcf;psd;psb;kra;ora;wmf;3fr;ari;arw;bay;bmq;cap;cin;cine;cr2;cr3;crw;cs1;dc2;dcr;dng;erf;fff;hdr;ia;iiq;k25;kc2;kdc;mdc;mef;mos;mrw;nef;nrw;orf;ori;pef;pxn;qtk;raf;raw;rdc;rw2;rwl;sr2;srf;srw;sti;x3f;');
INSERT INTO Settings VALUES('databaseVideoFormats','mpeg;mpg;mpe;mts;vob;avi;divx;wmv;asf;mp4;3gp;mov;3g2;m4v;m2v;mkv;webm;mng;m2ts');
INSERT INTO Settings VALUES('databaseAudioFormats','ogg;oga;flac;wv;ape;mpc;au;m4b;aax;aa;mp3;aac;m4a;m4p;caf;aiff;wma;wav');
INSERT INTO Settings VALUES('databaseIgnoreDirectoryFormats','@eaDir');
INSERT INTO Settings VALUES('FilterSettingsVersion','17');
INSERT INTO Settings VALUES('DcrawFilterSettingsVersion','8');
INSERT INTO Settings VALUES('databaseUUID','{7233b39a-c67a-4472-a530-158f861c877a}');
INSERT INTO Settings VALUES('Locale','UTF-8');
INSERT INTO Settings VALUES('DBVersion','16');
INSERT INTO Settings VALUES('DBVersionRequired','16');
INSERT INTO Settings VALUES('DeleteRemovedCompleteScanCount','2');
INSERT INTO Settings VALUES('Scanned','2026-12-24T13:21:38');
CREATE TABLE ImageHistory
                    (imageid INTEGER PRIMARY KEY,
                    uuid TEXT,
                    history TEXT);
CREATE TABLE ImageRelations
                    (subject INTEGER,
                    object INTEGER,
                    type INTEGER,
                    UNIQUE(subject, object, type));
CREATE TABLE TagProperties
                    (tagid INTEGER,
                    property TEXT,
                    value TEXT);
INSERT INTO TagProperties VALUES(1,'internalTag',NULL);
INSERT INTO TagProperties VALUES(2,'internalTag',NULL);
INSERT INTO TagProperties VALUES(3,'internalTag',NULL);
INSERT INTO TagProperties VALUES(5,'person',NULL);
INSERT INTO TagProperties VALUES(5,'unknownPerson',NULL);
INSERT INTO TagProperties VALUES(6,'person',NULL);
INSERT INTO TagProperties VALUES(6,'ignoredPerson',NULL);
INSERT INTO TagProperties VALUES(7,'person',NULL);
INSERT INTO TagProperties VALUES(7,'unconfirmedPerson',NULL);
INSERT INTO TagProperties VALUES(9,'internalTag',NULL);
INSERT INTO TagProperties VALUES(10,'internalTag',NULL);
INSERT INTO TagProperties VALUES(11,'internalTag',NULL);
INSERT INTO TagProperties VALUES(12,'internalTag',NULL);
INSERT INTO TagProperties VALUES(13,'internalTag',NULL);
INSERT INTO TagProperties VALUES(14,'internalTag',NULL);
INSERT INTO TagProperties VALUES(15,'internalTag',NULL);
INSERT INTO TagProperties VALUES(16,'internalTag',NULL);
INSERT INTO TagProperties VALUES(17,'internalTag',NULL);
INSERT INTO TagProperties VALUES(18,'internalTag',NULL);
INSERT INTO TagProperties VALUES(19,'internalTag',NULL);
INSERT INTO TagProperties VALUES(20,'internalTag',NULL);
INSERT INTO TagProperties VALUES(21,'internalTag',NULL);
INSERT INTO TagProperties VALUES(22,'internalTag',NULL);
INSERT INTO TagProperties VALUES(23,'person','Bob Unverknüpft');
INSERT INTO TagProperties VALUES(23,'faceEngineId','Bob Unverknüpft');
INSERT INTO TagProperties VALUES(24,'person','Janice Ann Adams');
INSERT INTO TagProperties VALUES(24,'faceEngineId','Janice Ann Adams');
INSERT INTO TagProperties VALUES(25,'person','Alice Perkins');
INSERT INTO TagProperties VALUES(25,'faceEngineId','Alice Perkins');
INSERT INTO TagProperties VALUES(26,'person','Edwin Michael Smith');
INSERT INTO TagProperties VALUES(26,'faceEngineId','Edwin Michael Smith');
INSERT INTO TagProperties VALUES(29,'internalTag',NULL);
INSERT INTO TagProperties VALUES(30,'internalTag',NULL);
CREATE TABLE ImageTagProperties
                    (imageid INTEGER,
                    tagid INTEGER,
                    property TEXT,
                    value TEXT);
INSERT INTO ImageTagProperties VALUES(2,23,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(2,24,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(4,23,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(4,24,'tagRegion','<rect x="140" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(6,25,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(6,23,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(8,25,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(8,26,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(10,26,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(10,24,'tagRegion','<rect x="140" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(12,25,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(12,23,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(13,24,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(14,25,'tagRegion','<rect x="140" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(14,23,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(14,26,'tagRegion','<rect x="240" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(15,26,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(16,23,'tagRegion','<rect x="360" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(16,26,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(16,24,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(17,23,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(18,25,'tagRegion','<rect x="360" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(18,26,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(18,24,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(19,23,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(20,25,'tagRegion','<rect x="240" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(20,23,'tagRegion','<rect x="140" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(20,26,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(21,25,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(22,25,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(22,23,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(22,24,'tagRegion','<rect x="360" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(23,23,'tagRegion','<rect x="40" y="225" width="80" height="150"/>');
INSERT INTO ImageTagProperties VALUES(24,23,'tagRegion','<rect x="60" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(24,26,'tagRegion','<rect x="210" y="150" width="120" height="100"/>');
INSERT INTO ImageTagProperties VALUES(24,24,'tagRegion','<rect x="360" y="150" width="120" height="100"/>');
CREATE INDEX dir_index  ON Images (album);
CREATE INDEX hash_index ON Images (uniqueHash);
CREATE INDEX tag_index  ON ImageTags (tagid);
CREATE INDEX tag_id_index  ON ImageTags (imageid);
CREATE INDEX image_name_index ON Images (name);
CREATE INDEX creationdate_index ON ImageInformation (creationDate);
CREATE INDEX comments_imageid_index ON ImageComments (imageid);
CREATE INDEX copyright_imageid_index ON ImageCopyright (imageid);
CREATE INDEX uuid_index ON ImageHistory (uuid);
CREATE INDEX subject_relations_index ON ImageRelations (subject);
CREATE INDEX object_relations_index ON ImageRelations (object);
CREATE INDEX tagproperties_index ON TagProperties (tagid);
CREATE INDEX imagetagproperties_index ON ImageTagProperties (imageid, tagid);
CREATE INDEX imagetagproperties_imageid_index ON ImageTagProperties (imageid);
CREATE INDEX imagetagproperties_tagid_index ON ImageTagProperties (tagid);
CREATE TRIGGER delete_albumroot DELETE ON AlbumRoots
                    BEGIN
                        DELETE FROM Albums
                        WHERE Albums.albumRoot = OLD.id;
                    END;
CREATE TRIGGER delete_album DELETE ON Albums
                BEGIN
                    DELETE FROM Images
                    WHERE Images.album = OLD.id;
                END;
CREATE TRIGGER delete_image DELETE ON Images
                    BEGIN
                        DELETE FROM ImageTags          WHERE imageid=OLD.id;
                        DELETE From ImageInformation   WHERE imageid=OLD.id;
                        DELETE From ImageMetadata      WHERE imageid=OLD.id;
                        DELETE From VideoMetadata      WHERE imageid=OLD.id;
                        DELETE From ImagePositions     WHERE imageid=OLD.id;
                        DELETE From ImageComments      WHERE imageid=OLD.id;
                        DELETE From ImageCopyright     WHERE imageid=OLD.id;
                        DELETE From ImageProperties    WHERE imageid=OLD.id;
                        DELETE From ImageHistory       WHERE imageid=OLD.id;
                        DELETE FROM ImageRelations     WHERE subject=OLD.id OR object=OLD.id;
                        DELETE FROM ImageTagProperties WHERE imageid=OLD.id;
                        UPDATE Albums SET icon=null    WHERE icon=OLD.id;
                        UPDATE Tags SET icon=null      WHERE icon=OLD.id;
                    END;
CREATE TRIGGER delete_tag DELETE ON Tags
                    BEGIN
                        DELETE FROM ImageTags WHERE tagid=OLD.id;
                        DELETE FROM TagProperties WHERE tagid=OLD.id;
                        DELETE FROM ImageTagProperties WHERE tagid=OLD.id;
                    END;
CREATE TRIGGER insert_tagstree AFTER INSERT ON Tags
                    BEGIN
                    INSERT INTO TagsTree
                        SELECT NEW.id, NEW.pid
                        UNION
                        SELECT NEW.id, pid FROM TagsTree WHERE id=NEW.pid;
                    END;
CREATE TRIGGER delete_tagstree DELETE ON Tags
                    BEGIN
                        DELETE FROM Tags
                        WHERE id  IN (SELECT id FROM TagsTree WHERE pid=OLD.id);
                        DELETE FROM TagsTree
                        WHERE id IN (SELECT id FROM TagsTree WHERE pid=OLD.id);
                        DELETE FROM TagsTree
                        WHERE id=OLD.id;
                    END;
CREATE TRIGGER move_tagstree UPDATE OF pid ON Tags
                    BEGIN
                        DELETE FROM TagsTree
                            WHERE
                            ((id = OLD.id)
                            OR
                            id IN (SELECT id FROM TagsTree WHERE pid=OLD.id))
                            AND
                            pid IN (SELECT pid FROM TagsTree WHERE id=OLD.id);
                        INSERT INTO TagsTree
                            SELECT NEW.id, NEW.pid
                            UNION
                            SELECT NEW.id, pid FROM TagsTree WHERE id=NEW.pid
                            UNION
                            SELECT id, NEW.pid FROM TagsTree WHERE pid=NEW.id
                            UNION
                            SELECT A.id, B.pid FROM TagsTree A, TagsTree B
                            WHERE
                            A.pid = NEW.id AND B.id = NEW.pid;
                    END;
COMMIT;
