from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List

import sys
import os
import math
import pickle
import numpy as np
import random

# Fix path to import movielens
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from movielens import *
from sklearn.cluster import KMeans

app = FastAPI()

# Data loading
users = []
items = []

d = Dataset()
d.load_users("data/u.user", users)
d.load_items("data/u.item", items)

n_users = len(users)
n_items = len(items)

# Load existing utility matrix
utility_matrix = pickle.load(open("utility_matrix.pkl", "rb"), encoding='latin1')

# Calculate average rating for each user
for i in range(0, 943): # 943 is the original n_users
    x = utility_matrix[i]
    users[i].avg_r = sum(a for a in x if a > 0) / sum(a > 0 for a in x) if sum(a > 0 for a in x) > 0 else 0

# Perform clustering on items to get genre clusters
movie_genre = []
for movie in items:
    movie_genre.append([movie.unknown, movie.action, movie.adventure, movie.animation, movie.childrens, movie.comedy,
                        movie.crime, movie.documentary, movie.drama, movie.fantasy, movie.film_noir, movie.horror,
                        movie.musical, movie.mystery, movie.romance, movie.sci_fi, movie.thriller, movie.war, movie.western])

movie_genre = np.array(movie_genre)
cluster = KMeans(n_clusters=19, n_init=10)
cluster.fit_predict(movie_genre)

# Similarity Function
def pcs(x, y, ut, u_list):
    A = ut[x - 1]
    B = ut[y - 1]
    
    avg_x = u_list[x - 1].avg_r
    avg_y = u_list[y - 1].avg_r
    
    num = sum((a - avg_x) * (b - avg_y) for a, b in zip(A, B) if a > 0 and b > 0)
    den1 = sum((a - avg_x) ** 2 for a in A if a > 0)
    den2 = sum((b - avg_y) ** 2 for b in B if b > 0)
    
    den = (den1 ** 0.5) * (den2 ** 0.5)
    if den == 0:
        return 0
    else:
        return num / den

class RatingInput(BaseModel):
    item_id: int
    rating: int

class RecommendRequest(BaseModel):
    ratings: List[RatingInput]

@app.get("/api/movies")
def get_movies():
    # Pick 5 random from original, 5 from our newly added (IDs 1683 to 1690)
    original_pool = [i for i in items if i.id <= 1682]
    new_pool = [i for i in items if i.id > 1682]
    
    selected = random.sample(original_pool, 5) + random.sample(new_pool, min(5, len(new_pool)))
    random.shuffle(selected)
    
    response = []
    for m in selected:
        m_genres = []
        if m.unknown: m_genres.append("Unknown")
        if m.action: m_genres.append("Action")
        if m.adventure: m_genres.append("Adventure")
        if m.animation: m_genres.append("Animation")
        if m.childrens: m_genres.append("Children's")
        if m.comedy: m_genres.append("Comedy")
        if m.crime: m_genres.append("Crime")
        if m.documentary: m_genres.append("Documentary")
        if m.drama: m_genres.append("Drama")
        if m.fantasy: m_genres.append("Fantasy")
        if m.film_noir: m_genres.append("Film-Noir")
        if m.horror: m_genres.append("Horror")
        if m.musical: m_genres.append("Musical")
        if m.mystery: m_genres.append("Mystery")
        if m.romance: m_genres.append("Romance")
        if m.sci_fi: m_genres.append("Sci-Fi")
        if m.thriller: m_genres.append("Thriller")
        if m.war: m_genres.append("War")
        if m.western: m_genres.append("Western")
        
        response.append({
            "id": m.id,
            "title": m.title,
            "genres": m_genres
        })
        
    return response

@app.post("/api/recommend")
def recommend(req: RecommendRequest):
    new_user_vector = np.zeros(19)
    for r in req.ratings:
        c_label = cluster.labels_[r.item_id - 1]
        if new_user_vector[c_label] != 0:
            new_user_vector[c_label] = (new_user_vector[c_label] + r.rating) / 2
        else:
            new_user_vector[c_label] = r.rating
            
    # Calculate new user's average
    avg_r = sum(a for a in new_user_vector if a > 0) / sum(a > 0 for a in new_user_vector) if sum(a > 0 for a in new_user_vector) > 0 else 3.0
    
    # Create temporary user for the new user (ID = 944)
    temp_user = User(944, 21, 'M', 'student', 110018)
    temp_user.avg_r = avg_r
    temp_users_list = users[:943] + [temp_user]
    
    utility_new = np.vstack((utility_matrix[:943], new_user_vector))
    
    pcs_matrix = np.zeros(944)
    for i in range(0, 943):
        pcs_matrix[i] = pcs(944, i + 1, utility_new, temp_users_list)
        
    user_index = np.arange(943)
    sorted_users = sorted(zip(pcs_matrix[:943], user_index), key=lambda pair: pair[0], reverse=True)
    top_5_users = [x for (y,x) in sorted_users][:5]
    top_5_scores = [y for (y,x) in sorted_users][:5]
    
    confidence_score = 0
    if len(top_5_scores) > 0:
        avg_score = sum(top_5_scores[:3]) / min(3, len(top_5_scores))
        confidence_score = int(max(0, min(1, avg_score)) * 100)
    
    top_clusters = []
    for u_idx in top_5_users:
        maxi = 0
        maxe = 0
        for j in range(0, 19):
            if maxe < utility_matrix[u_idx][j]:
                maxe = utility_matrix[u_idx][j]
                maxi = j
        top_clusters.append(maxi)
        
    top_clusters = list(set(top_clusters))
    
    recommended_movies = []
    user_rated_ids = [r.item_id for r in req.ratings]
    
    for item in items:
        if item.id in user_rated_ids:
            continue
        
        c_label = cluster.labels_[item.id - 1]
        if c_label in top_clusters:
            if item.release_date:
                try:
                    year = int(item.release_date.split('-')[-1])
                    if year > 2015:
                        recommended_movies.append({
                            "id": item.id,
                            "title": item.title
                        })
                except:
                    pass
                    
    # Shuffle and pick top 6 unique movies
    random.shuffle(recommended_movies)
    final_recs = []
    seen = set()
    for m in recommended_movies:
        if m["title"] not in seen:
            seen.add(m["title"])
            final_recs.append(m)
            if len(final_recs) >= 6:
                break
                
    # If not enough, fallback to other >2015 movies regardless of cluster
    if len(final_recs) < 3:
        all_new = [i for i in items if i.release_date and i.id not in user_rated_ids]
        new_valid = []
        for i in all_new:
            try:
                if int(i.release_date.split('-')[-1]) > 2015:
                    new_valid.append(i)
            except:
                pass
        random.shuffle(new_valid)
        for m in new_valid:
            if m.title not in seen:
                seen.add(m.title)
                final_recs.append({"id": m.id, "title": m.title})
                if len(final_recs) >= 6:
                    break
    
    genres = ["unknown", "action", "adventure", "animation", "childrens", "comedy", "crime", "documentary", "drama", "fantasy", "film_noir", "horror", "musical", "mystery", "romance", "science fiction", "thriller", "war", "western"]
    result_genres = list(set([genres[i] for i in top_clusters]))

    return {
        "recommended_movies": final_recs,
        "recommended_genres": result_genres,
        "confidence_score": confidence_score
    }

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def read_root():
    return FileResponse("static/index.html")

