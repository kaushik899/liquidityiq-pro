"""Local ML evidence retrieval. Trained on synthetic intent examples, not client data.
Cosine nearest-neighbour retrieval; no generated claims. Not a general-purpose chatbot.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.metrics.pairwise import cosine_similarity
from functools import lru_cache

TRAIN={
 'F01':['What is the total cash balance?', 'How much money is available across all portfolios?', 'What is the size of the treasury book?', 'Show the combined value of the currency balances'],
 'F02':['What is the portfolio net yield after fees?', 'What is the annualised income?', 'How much interest does this allocation earn at initial rates?', 'What are the starting yields and charges?'],
 'F03':['How resilient is the portfolio under liquidity stress?', 'Can the portfolio cover a sudden redemption delay?', 'Are there any shortfalls in cash funding?', 'What happens if the bank is unavailable?','How well can we meet obligations during market stress?'],
 'F04':['What is the cost of the safer allocation?', 'What yield do we sacrifice for resilience?', 'Compare the base and stress constrained income', 'What is the income trade-off of extra protection?'],
 'F05':['What are the controls and governance process?', 'How do you check issuer concentration and credit caps?', 'How are policy limits verified?', 'Which risk constraints are independently tested?'],
 'F06':['What happens when interest rates rise?', 'How sensitive is the portfolio to changes in rates?', 'Show the duration and basis point shock', 'What is the mark to market impact of a rate move?'],
 'F07':['Are these real market quotes?', 'Where do your market data and assumptions come from?', 'What is the source of the yields and fees?', 'What is the date and provenance of the information?'],
 'F08':['How do you manage foreign exchange and currency funding?', 'Can dollars pay sterling obligations?', 'How do you translate foreign balances into pounds?', 'Do you hedge exchange rate exposure?'],
 'F09':['What types of products are included?', 'Do you use money market funds or bills?', 'Which cash investment instruments can be compared?', 'What is included in the product catalogue?'],
 'F10':['Who approves the analysis?', 'How is the review workflow recorded?', 'How do you keep an audit trail?', 'Is this ready for trade execution?'],
 'F11':['How does artificial intelligence work here?', 'How do you prevent AI hallucinations?', 'What does the language model do?', 'How do you keep calculations independent of AI?'],
 'F12':['How could tokenisation be used?', 'What are the digital asset pilot requirements?', 'What are the blockchain custody and settlement considerations?', 'What needs to be checked before using tokenised money market funds?'],
}
# Disjoint authored examples, not an independent external validation dataset.
EVAL=[('How large is the combined treasury balance?','F01'),('What are the net annualised earnings?','F02'),('How much cash is missing during redemption stress?','F03'),('What income is forgone for a more resilient portfolio?','F04'),('How is compliance with issuer limits checked?','F05'),('What is the effect of a 100 basis point rate increase?','F06'),('Is the input pricing synthetic or live?','F07'),('Do currencies fund each other?','F08'),('Which instruments are in your catalogue?','F09'),('Who signs off a run?','F10'),('Can the model invent numbers?','F11'),('What is required for a tokenised fund pilot?','F12')]
@lru_cache(maxsize=1)
def model():
    examples=[(k,q) for k,qs in TRAIN.items() for q in qs];v=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),stop_words='english',sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),sublinear_tf=True))]);X=v.fit_transform([q for k,q in examples]);return v,X,[k for k,q in examples]
def retrieve(question):
    v,X,ids=model();scores=cosine_similarity(v.transform([question]),X)[0];out={}
    for k,s in zip(ids,scores):out[k]=max(out.get(k,0),float(s))
    return sorted(out.items(),key=lambda x:-x[1])
