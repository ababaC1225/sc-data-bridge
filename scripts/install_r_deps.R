options(repos = c(CRAN = "https://cloud.r-project.org"))
if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager")
install.packages(c("Seurat", "SeuratObject", "jsonlite"))
BiocManager::install(c("anndataR", "rhdf5"), ask = FALSE, update = FALSE)
