-- Run against an existing application database to add profile storage.
CREATE TABLE IF NOT EXISTS UserProfiles (
    UserID int PRIMARY KEY,
    FullName varchar(255) NOT NULL,
    Avatar MEDIUMBLOB,
    FOREIGN KEY (UserID) REFERENCES Users(UserID)
);
