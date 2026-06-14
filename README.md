# Task for University of Sussex 

### Setup

1. Fork this repository
2. Install dependencies: `pip install -r requirements.txt`
3. Add the `KTP_task_datasets.xls` file into the `data/` directory
4. Run the notebooks

### Explanation 

An initial descriptive analysis of the data is included in `notebooks/initial_analysis.ipynb`. The notebook includes visualisations and some basic statistical tests to explore the data.

The notebook `notebooks/cca_analysis.ipynb` contains further analysis using canonical-correlation analysis (CCA), this builds on the very simple cross-correlation heatmaps presented in the initial analysis. This analysis has not been fully written-up in the report.

### Conclusion and recommendations

We were surprised to encounter the strong *negative* correlation between exposure time and impurity rrt 1.23. In general, the measurements of this impurity decrease with increasing exposure time. This makes correlation analyses difficult because a combined "degradation coefficient" (combining the increases of the impurities and the decay of the assay) will not necessarily increase with "worse" environmental conditions (which would include a longer exposure time). 

Our next steps are to create a new "environment coefficient" by combining only temperature and humidity, then plotting impurity rrt 1.23 against this and against exposure time separately. 