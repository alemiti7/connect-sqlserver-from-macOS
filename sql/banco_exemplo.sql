-- Banco de demonstração com dados FICTÍCIOS.
-- Execute como administrador (SSMS ou sqlcmd). Troque a senha antes de usar.
CREATE DATABASE lab_macos;
GO
USE lab_macos;
GO
CREATE TABLE dbo.PEDIDOS (
    ID      INT PRIMARY KEY,
    CLIENTE NVARCHAR(100) NOT NULL,
    DATA    DATE          NOT NULL,
    VALOR   DECIMAL(12,2) NOT NULL
);
INSERT INTO dbo.PEDIDOS VALUES
    (1, N'Cliente Alfa', '2026-01-10', 150.00),
    (2, N'Cliente Beta', '2026-02-05', 320.50),
    (3, N'Cliente Gama', '2026-03-20',  89.90);
GO
CREATE LOGIN leitor_mac WITH PASSWORD = 'Troque_Esta_Senha_123!';
CREATE USER leitor_mac FOR LOGIN leitor_mac;
GRANT SELECT ON dbo.PEDIDOS TO leitor_mac;
GO
