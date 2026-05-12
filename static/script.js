let movies = [];
let currentMovieIndex = 0;
let userRatings = [];

const loader = document.getElementById('loader');
const ratingSection = document.getElementById('rating-section');
const resultsSection = document.getElementById('results-section');
const movieTitle = document.getElementById('movie-title');
const progress = document.getElementById('progress');
const genreList = document.getElementById('genre-list');
const stars = document.querySelectorAll('.star');
const skipBtn = document.getElementById('skip-btn');

// Initialize app
async function init() {
    try {
        const response = await fetch('/api/movies');
        movies = await response.json();
        
        loader.classList.add('hidden');
        ratingSection.classList.remove('hidden');
        
        displayCurrentMovie();
    } catch (error) {
        console.error("Failed to load movies:", error);
        loader.innerHTML = "<p>Failed to connect to the server. Please ensure the backend is running.</p>";
    }
}

function displayCurrentMovie() {
    if (currentMovieIndex >= movies.length) {
        submitRatings();
        return;
    }
    
    // Update progress
    const progressPercent = (currentMovieIndex / movies.length) * 100;
    progress.style.width = `${progressPercent}%`;
    
    // Update content with small animation
    movieTitle.style.opacity = '0';
    movieTitle.style.transform = 'translateY(10px)';
    
    setTimeout(() => {
        movieTitle.textContent = movies[currentMovieIndex].title;
        const genresP = document.getElementById('movie-genres');
        genresP.textContent = movies[currentMovieIndex].genres ? movies[currentMovieIndex].genres.join(' • ') : '';
        
        movieTitle.style.opacity = '1';
        movieTitle.style.transform = 'translateY(0)';
        movieTitle.style.transition = 'all 0.4s ease';
        
        // Reset stars
        stars.forEach(s => s.classList.remove('active'));
    }, 200);
}

// Handle star clicks
stars.forEach(star => {
    star.addEventListener('click', (e) => {
        const rating = parseInt(e.target.getAttribute('data-value'));
        const movieId = movies[currentMovieIndex].id;
        
        userRatings.push({ item_id: movieId, rating: rating });
        
        // Visual feedback
        e.target.style.transform = 'scale(1.3)';
        setTimeout(() => e.target.style.transform = 'scale(1)', 200);
        
        currentMovieIndex++;
        displayCurrentMovie();
    });
});

// Handle skip
skipBtn.addEventListener('click', () => {
    currentMovieIndex++;
    displayCurrentMovie();
});

// Submit and get recommendations
async function submitRatings() {
    ratingSection.classList.add('hidden');
    loader.classList.remove('hidden');
    loader.innerHTML = '<div class="spinner"></div><p>Analyzing your cinematic DNA...</p>';
    
    try {
        const response = await fetch('/api/recommend', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ ratings: userRatings })
        });
        
        const data = await response.json();
        showResults(data.recommended_movies, data.recommended_genres, data.confidence_score);
    } catch (error) {
        console.error("Failed to get recommendations:", error);
        loader.innerHTML = "<p>Error generating recommendations. Please try again.</p>";
    }
}

function showResults(movies, genres, confidence) {
    loader.classList.add('hidden');
    resultsSection.classList.remove('hidden');
    
    const confidenceBadge = document.getElementById('confidence-badge');
    if (confidence !== undefined) {
        confidenceBadge.textContent = `${confidence}% Match Confidence`;
    }
    
    const genreList = document.getElementById('genre-list');
    const movieList = document.getElementById('movie-list');
    
    genreList.innerHTML = '';
    movieList.innerHTML = '';
    
    // Display genres
    const validGenres = genres ? genres.filter(g => g !== 'unknown') : [];
    if (validGenres.length === 0) {
        genreList.innerHTML = '<div class="genre-tag">Eclectic Mix</div>';
    } else {
        validGenres.forEach(genre => {
            const tag = document.createElement('div');
            tag.className = 'genre-tag';
            tag.textContent = genre;
            genreList.appendChild(tag);
        });
    }

    // Display movies
    if (!movies || movies.length === 0) {
        movieList.innerHTML = '<div class="genre-tag">No recent movies found matching your taste.</div>';
        return;
    }

    movies.forEach((movie, index) => {
        const tag = document.createElement('div');
        tag.className = 'genre-tag';
        tag.textContent = movie.title;
        tag.style.borderColor = '#fbbf24';
        tag.style.color = '#fef3c7';
        movieList.appendChild(tag);
    });
}

// Start the app
init();
