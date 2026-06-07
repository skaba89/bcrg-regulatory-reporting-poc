# BCRG Regulatory Reporting Hub POC

Portail national de reporting réglementaire pour la Banque Centrale de la République de Guinée.

## Objectif

Remplacer les échanges Excel / email par une plateforme sécurisée permettant aux banques de déposer leurs déclarations réglementaires et à la BCRG de contrôler, valider et suivre les reportings.

## Stack

- FastAPI
- React + TypeScript + Vite
- PostgreSQL
- Docker Compose

## Lancement

```bash
docker compose up -d --build
```

## Accès

- Frontend : http://localhost:5174
- API : http://localhost:8002/docs
- PostgreSQL : localhost:5436
