args <- commandArgs(trailingOnly = TRUE)
action <- args[[1]]
required <- c("SeuratObject", "Matrix", "jsonlite")
if (action %in% c("convert", "doctor")) required <- c(required, "Seurat", "anndataR", "rhdf5")
missing <- required[!vapply(required, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) stop("Missing R packages: ", paste(missing, collapse = ", "),
                          ". Run Rscript scripts/install_r_deps.R")
suppressPackageStartupMessages(library(SeuratObject))
suppressPackageStartupMessages(library(Matrix))
if (action == "doctor") {
  print(vapply(required, function(x) as.character(packageVersion(x)), character(1)))
  quit(status = 0)
}
source <- args[[2]]
destination <- args[[3]]
cfg <- jsonlite::read_json(args[[4]], simplifyVector = TRUE)
assay <- cfg$assay

load_seurat <- function(path) {
  obj <- readRDS(path)
  if (!inherits(obj, "Seurat")) stop("RDS must contain a Seurat object.")
  if (!(assay %in% Assays(obj))) stop("Assay not found: ", assay)
  obj
}

if (action == "inspect") {
  obj <- load_seurat(source)
  cells <- colnames(obj)
  genes <- rownames(obj[[assay]])
  frame <- function(x) {
    result <- lapply(x, function(col) {
      if (is.factor(col)) {
        list(type = jsonlite::unbox("factor"), values = unname(as.character(col)),
             levels = unname(levels(col)), ordered = jsonlite::unbox(is.ordered(col)))
      } else {
        if (!is.atomic(col)) stop("Unsupported list metadata column.")
        list(type = jsonlite::unbox(class(col)[[1]]), values = unname(col))
      }
    })
    if (!length(result)) return(structure(list(), names = character()))
    result
  }
  counter <- 0L
  export_matrix <- function(m) {
    counter <<- counter + 1L
    filename <- paste0("matrix-", counter, ".mtx")
    writeMM(as(as(m, "generalMatrix"), "CsparseMatrix"), file.path(destination, filename))
    list(file = jsonlite::unbox(filename), rows = unname(rownames(m)), columns = unname(colnames(m)))
  }
  layers <- Layers(obj[[assay]])
  matrices <- setNames(lapply(layers, function(k) {
    export_matrix(t(LayerData(obj[[assay]], layer = k)))
  }), layers)
  reductions <- Reductions(obj)
  embeddings <- setNames(lapply(reductions, function(k) export_matrix(Embeddings(obj[[k]]))),
                         reductions)
  unsupported <- c(
    paste0("assay/", setdiff(Assays(obj), assay)),
    paste0("graphs/", names(obj@graphs)), paste0("neighbors/", names(obj@neighbors)),
    paste0("images/", names(obj@images)), paste0("misc/", names(obj@misc)),
    paste0("tools/", names(obj@tools)), paste0("commands/", names(obj@commands))
  )
  # paste0(prefix, character()) returns prefix in R; only emit actual entries.
  unsupported <- unsupported[!grepl("/$", unsupported)]
  for (key in reductions) {
    if (length(Loadings(obj[[key]]))) unsupported <- c(unsupported, paste0("loadings/", key))
    if (length(Stdev(obj[[key]]))) unsupported <- c(unsupported, paste0("stdev/", key))
  }
  unsupported <- c(unsupported, "active.ident（Seurat 当前身份；需要时先复制到细胞注释列）",
                   "assay 分析状态（variable features、misc、key 等）")
  result <- list(cells = unname(cells), genes = unname(genes),
                 obs = frame(obj[[]][cells, , drop = FALSE]),
                 var = frame(obj[[assay]][[]][genes, , drop = FALSE]),
                 matrices = matrices,
                 embeddings = if (length(embeddings)) embeddings else structure(list(), names = character()),
                 unsupported = unname(unsupported))
  jsonlite::write_json(result, file.path(destination, "manifest.json"), auto_unbox = FALSE,
                       dataframe = "columns", na = "null", null = "null", digits = NA)
  quit(status = 0)
}

if (action != "convert") stop("Unknown action: ", action)
layer_mapping <- c()
for (role in c("counts", "data")) {
  if (!is.null(cfg[[role]])) layer_mapping[role] <- cfg[[role]]
}
if (grepl("\\.rds$", source, ignore.case = TRUE)) {
  obj <- load_seurat(source)
  if (length(obj@images)) stop("Spatial images are outside the RNA-only MVP scope.")
  adata <- anndataR::as_AnnData(
    obj, assay_name = assay, x_mapping = cfg$x,
    layers_mapping = if (length(layer_mapping)) layer_mapping else FALSE,
    obs_mapping = TRUE, var_mapping = TRUE, obsm_mapping = cfg$embeddings,
    varm_mapping = FALSE, obsp_mapping = FALSE, varp_mapping = FALSE, uns_mapping = FALSE)
  if (isTRUE(cfg$embeddings)) {
    for (key in Reductions(obj)) {
      # H5AD dataframes preserve reduction coordinate names (e.g. PC_1, UMAP_1).
      adata$obsm[[key]] <- as.data.frame(Embeddings(obj[[key]]), check.names = FALSE)
    }
  }
  adata$write_h5ad(destination)
} else {
  adata <- anndataR::read_h5ad(source)
  original_x <- adata$X
  get_matrix <- function(key) {
    if (key == "X") original_x else adata$layers[[sub("^layers/", "", key)]]
  }
  # Materialize selected roles before replacing X, so X can independently map to counts/data.
  selected <- lapply(layer_mapping, get_matrix)
  new_x <- get_matrix(cfg$x)
  adata$layers <- selected
  adata$X <- new_x
  mapping <- if (length(selected)) setNames(names(selected), names(selected)) else FALSE
  reductions <- list()
  if (isTRUE(cfg$embeddings)) {
    for (name in names(adata$obsm)) {
      values <- as.matrix(adata$obsm[[name]])
      if (length(dim(values)) != 2L || !is.numeric(values)) next
      columns <- colnames(values)
      key <- name
      if (length(columns)) {
        prefix <- sub("[0-9]+$", "", columns[[1]])
        if (grepl("^[A-Za-z][A-Za-z0-9]*_$", prefix) &&
            identical(columns, paste0(prefix, seq_len(ncol(values))))) key <- prefix
      }
      reductions[[name]] <- c(key = key, embeddings = name)
    }
  }
  obj <- adata$as_Seurat(
    assay_name = assay, x_mapping = "X", layers_mapping = mapping,
    object_metadata_mapping = TRUE, assay_metadata_mapping = TRUE,
    reduction_mapping = if (length(reductions)) reductions else FALSE,
    graph_mapping = FALSE, misc_mapping = FALSE)
  saveRDS(obj, destination)
}
