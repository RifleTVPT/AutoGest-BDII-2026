# AutoGest — Sistema de Gestão Integrada de Stand, Oficina e Personalização Automóvel

**Unidade Curricular:** Bases de Dados II (2026/2027)  
**Curso:** Licenciatura em Engenharia de Informática — ESTGV / IPV  

---

## 👥 Grupo de Trabalho (Turno P2)
* **André Correia** (n.º 30023)
* **Diogo Martins** (n.º 29990)
* **Gabriel Soares** (n.º 29998)
* **Guilherme Costa** (n.º 30010)

---

## 📌 Descrição do Projeto
O **AutoGest** é uma aplicação web desenvolvida em **Django (MTV)** que permite a gestão centralizada de três vertentes operacionais do setor automóvel:
1. **Stand de Vendas:** Gestão do stock de viaturas e emissão de faturas de venda.
2. **Oficina Mecânica:** Agendamento de reparações/revisões, controlo de quilometragens e abate automático de stock de peças.
3. **Centro de Tuning & Performance:** Fichas técnicas de modificação (*Stage 1, Stage 2*), registos de dinamómetro e venda de kits de performance.

A arquitetura assenta numa **Persistência Híbrida (*Polyglot Persistence*)**:
* **PostgreSQL:** Para transações financeiras, inventário e dados contratuais (100% abstraído em Django via *Stored Procedures* e *Views*).
* **MongoDB:** Para armazenamento desnormalizado de relatórios de dinamómetro, *snapshots* de faturas em JSON, métricas do *dashboard* e avaliações dos clientes.

---

## 📁 Estrutura do Repositório
```text
AutoGest-BDII-2026/
├── README.md                   <- Este ficheiro de documentação
├── sql/
│   ├── 01_schema_tables.sql    <- DDL de criação de tabelas e restrições
│   ├── 02_procedures.sql       <- Stored Procedures (Inserção, Atualização, Remoção)
│   ├── 03_views.sql            <- Vistas SQL para consultas
│   ├── 04_triggers.sql         <- Triggers de validação de stock e congelamento de preço/IVA
│   └── 05_roles_security.sql   <- Criação de papéis no PostgreSQL e permissões
├── mongodb/
│   └── init_collections.js     <- Script de inicialização do MongoDB e documentos de exemplo
└── autogest/                   <- Projeto Django (MTV)
    ├── manage.py
    ├── dadosutilizador.py      <- Ficheiro com credenciais de acesso às BDs
    ├── autogest/               <- Definições do projeto (settings.py, urls.py)
    └── autogest_app/           <- Módulo da aplicação (views, forms, basededados.py, templates)