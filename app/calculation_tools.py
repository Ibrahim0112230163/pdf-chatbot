"""Validate model-selected inputs, then dispatch to the existing Python calculators."""
import math
import re
from decimal import Decimal

from app.calculations import calculation

OPERATIONS = {
    "house_price": ("house_price", {"area","age"}, {"area","age"}),
    "bayes": ("bayes", set(), {"prevalence","sensitivity","false_positive_rate"}),
    "sigmoid": ("sigmoid", {"z"}, {"z"}),
    "gradient": ("gradient", {"weight","learning_rate","gradient"}, {"weight","learning_rate","gradient"}),
    "fraud_metrics": ("metrics", {"flagged","true_positive"}, {"flagged","true_positive","positive"}),
}


def model_calculation(request,question,hits):
    unknown = ("I don't know: the retrieved formula and explicit numerical inputs are insufficient for that calculation.",[])
    if not isinstance(request,dict) or request.get("operation") not in OPERATIONS:
        raise ValueError("Unsupported calculation operation")
    operation = request["operation"]
    formula_id,required,allowed = OPERATIONS[operation]
    args = request.get("arguments")
    if not isinstance(args,dict) or not required <= args.keys() or args.keys()-allowed:
        return unknown
    source = next((h for h in hits if h.get("formula_id")==formula_id),None)
    if source is None:
        return unknown
    text = question.replace(",","").replace("−","-")
    explicit = set()
    for match in re.finditer(r"(?<![\w.])-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?",text):
        value = Decimal(match[0])
        explicit.add(value)
        if re.match(r"\s*(?:%|percent)",text[match.end():],re.I):
            explicit.add(value/100)
    for value in args.values():
        if type(value) not in (int,float) or abs(value)>1e12 or not math.isfinite(value):
            return unknown
        if Decimal(str(value)) not in explicit:
            return unknown  # A language model may not fabricate inputs or unit conversions.
    if operation=="house_price":
        canonical = f"House price: {args['area']} square metres, {args['age']} years old."
    elif operation=="sigmoid":
        canonical = f"sigmoid z = {args['z']}"
    elif operation=="gradient":
        canonical = f"Gradient descent new weight: old weight {args['weight']}, learning rate {args['learning_rate']}, gradient {args['gradient']}"
    elif operation=="bayes":
        rates = dict(source["constants"],**args)
        canonical = f"Medical test positive: prevalence {rates['prevalence']*100}%, sensitivity {rates['sensitivity']*100}%, false positive rate {rates['false_positive_rate']*100}%"
    else:
        positive = args.get("positive",source["constants"]["positive"])
        canonical = f"Fraud precision and recall: flags {args['flagged']} transactions, {args['true_positive']} of them fraudulent, {positive} total fraudulent."
    return calculation(canonical,[source]) or unknown
