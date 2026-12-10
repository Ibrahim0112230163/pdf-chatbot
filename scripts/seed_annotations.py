"""Book-specific, visually reviewed transcriptions, not a generic PDF parser.

Run only when deliberately regenerating annotations from this reference book.
Normal ingestion verifies the recorded PDF hash; it never rebinds annotations.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build():
    tables = []

    def table(label, page, section, columns, rows):
        tables.append(dict(label="Table " + label, page=page, section=section,
                           columns=columns, rows=rows))

    table("1.2.1", 6, "1.2 Data, Features and Targets",
          ["House", "Area (m²)", "Bedrooms", "Age (years)", "Distance to centre (km)", "Price ($1000)"],
          [[1,82,2,15,6.5,210],[2,120,3,4,9,345],[3,65,1,32,2.1,190],
           [4,150,4,10,14.2,360],[5,98,3,22,4.8,268]])
    table("1.3.1",7,"1.3 Types of Learning",
          ["Paradigm","Training signal","Typical goal","Example algorithms"],
          [["Supervised","Inputs with correct labels","Predict labels for new cases","Linear and logistic regression, trees, SVM, neural networks"],
           ["Unsupervised","Inputs only","Discover hidden structure","k-means, Gaussian mixtures, PCA"],
           ["Reinforcement","Rewards from actions","Maximise long-term reward","Q-learning, policy-gradient methods"],
           ["Self-supervised","Labels derived from the data itself","Learn reusable representations","Masked-word prediction, contrastive learning"]])
    table("2.3.1",13,"2.3 Optimisation",["Method","Cost per step","Stability","Typical use"],
          [["Batch gradient descent","whole dataset","very smooth","small, convex problems"],
           ["Stochastic (SGD)","one example","noisy","streaming or very large data"],
           ["Mini-batch SGD","small batch","balanced","standard for neural networks"],
           ["SGD with momentum","small batch","smoother","deep networks, long valleys"],
           ["Adam","small batch","robust default","most deep-learning applications"]])
    table("3.5.1",18,"3.5 Regularisation",["Property","Ordinary least squares","Ridge","Lasso"],
          [["Penalty on weights","none","sum of squares","sum of absolute values"],
           ["Direct formula available","yes","yes","no"],
           ["Sets weights exactly to zero","no","no","yes"],
           ["Handles correlated features","poorly","well","keeps one, drops others"],
           ["Main benefit","simplicity","stability","feature selection"]])
    table("4.4.1",22,"4.4 Generative and Discriminative Approaches",["Property","Generative","Discriminative"],
          [["What it learns","how each class produces data","where the class boundary lies"],
           ["Examples","Naïve Bayes, discriminant analysis","logistic regression, SVM, neural nets"],
           ["With little data","often better","may overfit"],
           ["With lots of data","limited by its assumptions","usually more accurate"],
           ["Can create new examples","yes","no"],
           ["Missing feature values","handled naturally","need filling in first"]])
    table("5.3.1",25,"5.3 Measuring Classification Performance",["Actual class","Predicted positive","Predicted negative"],
          [["Positive","True positive (TP)","False negative (FN)"],
           ["Negative","False positive (FP)","True negative (TN)"]])
    table("5.3.2",26,"5.3 Measuring Classification Performance",["Measure","Calculation","Question answered"],
          [["Accuracy","(TP + TN) / all","What fraction is correct?"],
           ["Precision","TP / (TP + FP)","How reliable are the alarms?"],
           ["Recall","TP / (TP + FN)","How many positives were found?"],
           ["Specificity","TN / (TN + FP)","How many negatives were cleared?"],
           ["F1 score","harmonic mean of precision and recall","Balance of the two"]])
    table("5.5.1",28,"5.5 Diagnosing Problems",["Training error","Validation error","Diagnosis","Remedies"],
          [["High","High","Underfitting (high bias)","richer features, more flexible model, less regularisation, longer training"],
           ["Low","High","Overfitting (high variance)","more data, regularisation, simpler model, early stopping, augmentation"],
           ["Low","Low and close","Good fit","confirm once on the test set"]])
    table("6.1.1",30,"6.1 k-Nearest Neighbours",["Distance","Idea","Typical use"],
          [["Euclidean","straight-line distance","continuous measurements"],
           ["Manhattan","sum of differences along each axis","grid-like data, robustness to outliers"],
           ["Cosine","difference in direction only","documents, word and image embeddings"],
           ["Hamming","number of positions that differ","binary codes, categorical data"]])
    table("6.2.1",31,"6.2 Naïve Bayes",["Property","k-NN","Naïve Bayes"],
          [["Training effort","none (stores data)","one pass of counting"],
           ["Prediction effort","high (compares with all data)","very low"],
           ["Main assumption","similar inputs, similar outputs","features independent within class"],
           ["Needs feature scaling","yes","no"],["Many features","struggles","handles well"],
           ["Typical strength","flexible boundaries","text classification"]])
    table("7.2.1",35,"7.2 Ensemble Methods",["Property","Bagging / random forest","Gradient boosting"],
          [["How learners are trained","independently, in parallel","one after another"],
           ["Typical base learner","deep trees","shallow trees"],["Mainly reduces","variance","bias"],
           ["Risk of overfitting","low","higher; needs early stopping"],
           ["Key settings","number of trees, features per split","number of trees, depth, learning rate"]])
    table("7.3.1",36,"7.3 Support Vector Machines",["Kernel","Effect","Settings to tune"],
          [["Linear","straight boundaries in the original space","C only"],
           ["Polynomial","boundaries built from feature interactions","degree, C"],
           ["Radial basis function","smooth, flexible, local boundaries","width (gamma), C"]])
    table("8.2.1",40,"8.2 Activation Functions",["Name","Output range","Typical role and notes"],
          [["Sigmoid","0 to 1","output for binary classification; saturates"],
           ["tanh","−1 to 1","centred on zero; saturates; common in recurrent nets"],
           ["ReLU","0 upwards","default for hidden layers; fast and simple"],
           ["Leaky ReLU","all values","small slope for negatives avoids dead units"],
           ["Softmax","0 to 1, sums to 1","output layer for multiclass classification"]])
    table("9.3.1",46,"9.3 Dimensionality Reduction",["Method","Output","How it is fitted","Main choice"],
          [["k-means","one cluster per example","assign–update rounds","number of clusters"],
           ["Gaussian mixture","membership probabilities","expectation–maximisation","number and shape of components"],
           ["DBSCAN","clusters of any shape, plus noise","density search","neighbourhood size"],
           ["PCA","compact coordinates","eigen-decomposition","number of components"],
           ["Autoencoder","learned compact code","back-propagation","size of the bottleneck"]])
    table("A.1.1",47,"A.1 Algorithm Selection Guide",["Algorithm","Interpretability","Needs scaling","Scales to big data","Best suited for"],
          [["Linear / logistic regression","high","yes","yes","baselines, explanation, many sparse features"],
           ["k-nearest neighbours (k-NN)","medium","yes","slow","small, low-dimensional data"],
           ["Naïve Bayes","medium","no","yes","text classification"],
           ["Decision tree","high","no","yes","readable rules, mixed feature types"],
           ["Random forest","medium","no","yes","robust default for tables"],
           ["Gradient boosting","low","no","yes","highest accuracy on tables"],
           ["Kernel SVM","low","yes","slow","medium-sized, high-dimensional data"],
           ["Neural network","low","yes","yes","images, audio, text, very large data"]])

    figures = []

    def figure(label, page, section, top, description):
        figures.append(dict(label="Figure " + label, page=page, section=section,
                            top=top, description=description))

    figure("1.5.1",8,"1.5 The Machine Learning Workflow",90,
           "Workflow arrows: Define problem → Collect and clean data → Engineer features → Train model → Evaluate on validation set → Tune hyperparameters → Train model (loop). After tuning: Final test set check → Deploy and monitor. New data returns to collection. Test set is used only once after tuning.")
    figure("2.2.1",12,"2.2 Probability and Uncertainty",145,
           "Left: three Gaussian densities with mean 0 standard deviation 1 (blue), mean 0 standard deviation 2 (orange), mean 2 standard deviation 0.7 (green). The green curve is narrowest and tallest. Right: tilted elliptical contours of a bivariate Gaussian with correlation rho = 0.7, showing positive correlation.")
    figure("2.3.1",13,"2.3 Optimisation",210,
           "Gradient descent paths in an elongated valley. Learning rate 0.1 on the left converges smoothly to the minimum marked by a star. Learning rate 0.6 on the right zigzags across the valley. Both panels use weights w1 and w2 as axes.")
    figure("3.2.1",16,"3.2 Fitting by Least Squares",55,
           "Thirty blue noisy observations, an orange least-squares fitted line y_hat = 1.91x + 3.43, and dotted vertical residuals between observations and the line. Horizontal axis feature x; vertical axis target y.")
    figure("3.3.1",17,"3.3 Flexibility, Underfitting and Overfitting",105,
           "Three polynomial fits to 15 noisy wave samples: degree 1 underfits; degree 3 is a good fit; degree 12 overfits and swings sharply between samples. The dashed curve is the true pattern.")
    figure("3.4.1",18,"3.4 The Bias–Variance Trade-off",53,
           "As model complexity increases, squared bias falls, variance rises and expected test error forms a U-shaped curve. The sweet spot is at intermediate complexity. Dotted irreducible noise is a constant floor.")
    figure("4.1.1",21,"4.1 Logistic Regression",52,
           "Left: sigmoid S-curve maps score z to probability; at z = 0 probability is 0.5. Right: logistic regression probability surface for two groups, with a straight black decision boundary where probability equals one half.")
    figure("5.2.1",25,"5.2 Cross-Validation",53,
           "Five rows show five cross-validation rounds. In each round one of five folds is orange validation and four are blue training. Every fold serves as validation exactly once; five scores are averaged.")
    figure("5.3.1",27,"5.3 Measuring Classification Performance",55,
           "ROC plot: horizontal false positive rate, vertical true positive rate. Orange k-NN with k = 15 has AUC 0.95; blue logistic regression has AUC 0.86. k-NN ranks better in this example. The dashed diagonal is random guessing.")
    figure("5.5.1",27,"5.5 Diagnosing Problems",455,
           "Training loss falls throughout 100 epochs. Validation loss first falls then rises, so the gap widens. A dashed early-stop line is drawn near epoch 75 at the validation minimum. Exact minimum is not tabulated; epoch 75 is approximate.")
    figure("6.1.1",29,"6.1 k-Nearest Neighbours",492,
           "Decision regions on two interleaved crescents for k = 1, 15 and 75. One neighbour produces a jagged boundary and overfits; 15 is smoother and follows the crescents; 75 oversmooths the boundary.")
    figure("7.1.1",33,"7.1 Decision Trees",410,
           "Loan approval decision tree. Root: Income above 40k? If yes: Debt ratio above 0.45? Yes → Reject; no → Approve. If income is not above 40k: Has guarantor? Yes → Approve; no → Reject. At income exactly 40k use guarantor branch; at debt ratio exactly 0.45 use Approve on the high-income branch.")
    figure("7.1.2",34,"7.1 Decision Trees",185,
           "Impurity against proportion p of class 1. Entropy (bits), Gini multiplied by 2, and misclassification all vanish at p = 0 and p = 1 and peak at p = 0.5. Entropy and scaled Gini peak at 1; misclassification peaks at 0.5.")
    figure("7.3.1",36,"7.3 Support Vector Machines",52,
           "Left: straight maximum-margin SVM hyperplane, two dashed margin lines and circled support vectors. Right: curved RBF kernel boundary separates interleaved crescents. Support vectors lie on or inside the margins.")
    figure("8.1.1",39,"8.1 From Neurons to Networks",53,
           "Fully connected network: 3 input units → 4 units in hidden layer 1 → 4 units in hidden layer 2 → 2 output units. There are 36 connection weights and 10 biases, 46 trainable parameters total. Calculation: (3×4+4)+(4×4+4)+(4×2+2)=46.")
    figure("8.2.1",39,"8.2 Activation Functions",435,
           "Activation curves over inputs −4 to 4. Sigmoid is bounded between 0 and 1; tanh between −1 and 1. ReLU is zero for negative inputs and equals the positive input. Leaky ReLU has a small negative-side slope instead of a flat zero.")
    figure("9.1.1",43,"9.1 Clustering",438,
           "Three panels show k-means with three clusters after 1, 2 and 10 iterations. Crosses mark centroids. Poorly placed starting centroids migrate towards the centres of the three visible groups.")
    figure("9.3.1",45,"9.3 Dimensionality Reduction",240,
           "Left: correlated two-dimensional points; PC1 runs along greatest variation and PC2 is perpendicular. Right: scree plot for 8×8 digit images with 64 features. Orange cumulative explained variance approaches 1; blue individual contributions fall. Caption and worked example say about 20 components retain 90% of variation; this is approximate, not an exact threshold.")

    formulas = [
        dict(id="house_price", page=16, section="3.2 Fitting by Least Squares", label="",
             text="Worked house-price model: price in thousands of dollars = 40 + 2.1 × area in square metres − 1.5 × age in years. For 100 m² and 20 years: 220 thousand dollars. Residual = actual − predicted.",
             constants=dict(intercept=40, area_weight=2.1, age_weight=-1.5, dollars_per_unit=1000)),
        dict(id="bayes",page=11,section="2.2 Probability and Uncertainty",label="",
             text="Bayes' theorem: P(H|E) = P(E|H) × P(H) / P(E). Medical-test example: prevalence 0.01, sensitivity 0.95, false positive rate 0.05. Positive predictive value = sensitivity × prevalence / (sensitivity × prevalence + false_positive_rate × (1 − prevalence)).",
             constants=dict(prevalence=0.01,sensitivity=0.95,false_positive_rate=0.05)),
        dict(id="sigmoid",page=20,section="4.1 Logistic Regression",label="",
             text="Sigmoid(z) = 1 / (1 + exp(−z)). A score z of zero gives probability one half. Odds = p / (1−p); a unit feature increase with logistic weight w multiplies odds by exp(w).",constants={}),
        dict(id="gradient",page=13,section="2.3 Optimisation",label="",
             text="Gradient descent: new weight = old weight − learning rate × gradient.",constants={}),
        dict(id="metrics",page=26,section="5.3 Measuring Classification Performance",label="Table 5.3.2",
             text="Precision = TP/(TP+FP); recall = TP/(TP+FN); accuracy = (TP+TN)/(TP+FP+TN+FN); specificity = TN/(TN+FP); F1 = 2TP/(2TP+FP+FN). Fraud example: 10000 transactions, 100 fraudulent, 120 flagged, 80 truly fraudulent among flagged.",
             constants=dict(total=10000,positive=100,flagged=120,true_positive=80)),
    ]
    result = dict(pdf_sha256=hashlib.sha256((ROOT / "data/Machine_Learning_Essentials.pdf").read_bytes()).hexdigest(),
                  provenance="Codex inspected rendered PDF pages and transcribed table cells, figure relationships and formula models. No external knowledge source or vision API was used. Descriptions are AI-authored and should be reviewed by the applicant.",
                  tables=tables,figures=figures,formulas=formulas)
    (ROOT / "data/annotations.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Saved {len(tables)} tables, {len(figures)} figures, {len(formulas)} formula records")


if __name__ == "__main__":
    build()
