# Implemented wire diagram

This is the actual execution order in `run_workflow.py`, not the proposed live-data architecture. N02–N07 generate invented fixtures. N08 assembles and checks those fixtures (no GIS engine); N09 calls the real pinned RSATSIModel on synthetic records; N10–N13 screen land-use context, describe uncertainty, recommend sampling and export reports.

```mermaid
flowchart TD
    N01["N01 Investigation trigger"] --> N02["N02 Water-quality fixture"]
    N02 --> N03["N03 Satellite reflectance fixture"]
    N03 --> N04["N04 Rainfall fixture"]
    N04 --> N05["N05 Streamflow fixture"]
    N05 --> N06["N06 Land-use fixture"]
    N06 --> N07["N07 Watershed / terrain fixture"]
    N07 --> N08{"N08 Assemble and validate"}
    N08 -->|Invalid| STOP["Data-quality error; stop"]
    N08 -->|Valid| N09["N09 RSATSIModel + nutrient-ratio screen"]
    N09 --> N10["N10 Land-use context ranking"]
    N10 --> N11["N11 Uncertainty assessment"]
    N11 --> N12["N12 Confirmatory sampling plan"]
    N12 --> N13["N13 JSON and CSV report; local simulated alert"]
```

Arrows represent sequential execution, not a claim that each node consumes only the preceding node's output. The exact data dependencies and interfaces are documented in [WORKFLOW.md](WORKFLOW.md).

## Model interface

```mermaid
flowchart LR
    N02["N02 CHL + SAL"] --> N09A["N09 synthetic 90-row calibration table"]
    N03["N03 11 reflectance bands"] --> N09A
    N09A --> RS["RSATSIModel v2.5.1"]
    RS --> P["Predicted CHL; ATSI score and class"]
    N02 --> RULE["Separate nutrient-ratio screen"]
    RULE --> ALERT["Synthetic alert decision"]
    P --> REPORT["N13 investigation report"]
    ALERT --> REPORT
```

## Deployment boundary

The demonstration intentionally excludes physical sensors, external service calls, GIS raster processing and hydrologic source attribution. Land-use rankings are illustrative screening priorities and never evidence against a specific source. Real data, spatial processing, calibration, validation and human oversight are future engineering stages.
