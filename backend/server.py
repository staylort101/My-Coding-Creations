from fastapi import FastAPI, APIRouter, HTTPException, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
import aiohttp
import asyncio
from enum import Enum


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JSearch API Configuration
RAPIDAPI_KEY = os.environ['RAPIDAPI_KEY']
RAPIDAPI_HOST = os.environ['RAPIDAPI_HOST']
JSEARCH_BASE_URL = f"https://{RAPIDAPI_HOST}"

# Create the main app without a prefix
app = FastAPI(title="Job Scraper API", description="Job scraping API using JSearch")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


class ExperienceLevel(str, Enum):
    ENTRY = "entry"
    MID = "mid"
    SENIOR = "senior"
    EXECUTIVE = "executive"


class EmploymentType(str, Enum):
    FULLTIME = "FULLTIME"
    PARTTIME = "PARTTIME"
    CONTRACTOR = "CONTRACTOR"
    INTERN = "INTERN"


# Define Models
class Job(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str
    job_title: str
    employer_name: str
    job_description: str
    job_city: Optional[str] = None
    job_state: Optional[str] = None
    job_country: Optional[str] = None
    job_apply_link: str
    job_posted_at_datetime_utc: Optional[datetime] = None
    job_employment_type: Optional[str] = None
    job_salary_currency: Optional[str] = None
    job_salary_period: Optional[str] = None
    job_min_salary: Optional[float] = None
    job_max_salary: Optional[float] = None
    experience_level: Optional[ExperienceLevel] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    

class JobSearchRequest(BaseModel):
    job_title: str
    location: str = "United States"
    experience_level: Optional[ExperienceLevel] = None
    employment_type: Optional[EmploymentType] = None
    num_pages: int = 1


class JobSearchResponse(BaseModel):
    jobs: List[Job]
    total_jobs: int
    page: int
    per_page: int


class DatabaseStats(BaseModel):
    total_jobs: int
    last_updated: Optional[datetime] = None


class JSearchClient:
    def __init__(self):
        self.base_url = JSEARCH_BASE_URL
        self.headers = {
            'X-RapidAPI-Key': RAPIDAPI_KEY,
            'X-RapidAPI-Host': RAPIDAPI_HOST
        }
    
    async def search_jobs(self, query: str, location: str = "United States", num_pages: int = 1, employment_type: str = None) -> Dict[str, Any]:
        """Search jobs using JSearch API"""
        try:
            async with aiohttp.ClientSession() as session:
                params = {
                    'query': query,
                    'page': '1',
                    'num_pages': str(num_pages),
                    'date_posted': 'all'
                }
                
                if location:
                    params['location'] = location
                
                if employment_type:
                    params['employment_types'] = employment_type
                
                async with session.get(
                    f"{self.base_url}/search",
                    headers=self.headers,
                    params=params
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data
                    else:
                        error_text = await response.text()
                        raise HTTPException(status_code=response.status, detail=f"JSearch API error: {error_text}")
        except Exception as e:
            logger.error(f"Error searching jobs: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Error searching jobs: {str(e)}")
    
    def classify_experience_level(self, job_title: str, job_description: str, salary_min: Optional[float] = None) -> ExperienceLevel:
        """Classify experience level based on job title, description, and salary"""
        job_title_lower = job_title.lower()
        job_description_lower = job_description.lower() if job_description else ""
        
        # Executive level indicators
        if any(keyword in job_title_lower for keyword in ['director', 'vp', 'vice president', 'chief', 'head of', 'executive']):
            return ExperienceLevel.EXECUTIVE
        
        # Senior level indicators
        if any(keyword in job_title_lower for keyword in ['senior', 'sr.', 'lead', 'principal', 'staff']):
            return ExperienceLevel.SENIOR
        
        # Entry level indicators
        if any(keyword in job_title_lower for keyword in ['junior', 'jr.', 'entry', 'associate', 'intern', 'trainee']):
            return ExperienceLevel.ENTRY
        
        # Check description for experience requirements
        if job_description_lower:
            if any(phrase in job_description_lower for phrase in ['0-2 years', '1-2 years', 'entry level', 'no experience']):
                return ExperienceLevel.ENTRY
            elif any(phrase in job_description_lower for phrase in ['5+ years', '7+ years', '8+ years', '10+ years']):
                return ExperienceLevel.SENIOR
            elif any(phrase in job_description_lower for phrase in ['3-5 years', '4-6 years']):
                return ExperienceLevel.MID
        
        # Salary-based classification (if available)
        if salary_min:
            if salary_min >= 150000:
                return ExperienceLevel.SENIOR
            elif salary_min >= 100000:
                return ExperienceLevel.MID
            elif salary_min < 70000:
                return ExperienceLevel.ENTRY
        
        # Default to mid-level
        return ExperienceLevel.MID


# Initialize JSearch client
jsearch_client = JSearchClient()


@api_router.get("/")
async def root():
    return {"message": "Job Scraper API - Ready to search jobs!"}


@api_router.post("/search-jobs", response_model=JobSearchResponse)
async def search_jobs(search_request: JobSearchRequest):
    """Search for jobs using JSearch API and return results"""
    try:
        # Search jobs using JSearch API
        employment_type_param = search_request.employment_type.value if search_request.employment_type else None
        
        search_results = await jsearch_client.search_jobs(
            query=search_request.job_title,
            location=search_request.location,
            num_pages=search_request.num_pages,
            employment_type=employment_type_param
        )
        
        jobs = []
        if search_results.get('data'):
            for job_data in search_results['data']:
                try:
                    # Classify experience level
                    experience_level = jsearch_client.classify_experience_level(
                        job_data.get('job_title', ''),
                        job_data.get('job_description', ''),
                        job_data.get('job_min_salary')
                    )
                    
                    # Filter by experience level if specified
                    if search_request.experience_level and experience_level != search_request.experience_level:
                        continue
                    
                    # Parse date
                    posted_date = None
                    if job_data.get('job_posted_at_datetime_utc'):
                        try:
                            posted_date = datetime.fromisoformat(job_data['job_posted_at_datetime_utc'].replace('Z', '+00:00'))
                        except:
                            posted_date = None
                    
                    job = Job(
                        job_id=job_data.get('job_id', ''),
                        job_title=job_data.get('job_title', ''),
                        employer_name=job_data.get('employer_name', ''),
                        job_description=job_data.get('job_description', ''),
                        job_city=job_data.get('job_city'),
                        job_state=job_data.get('job_state'),
                        job_country=job_data.get('job_country'),
                        job_apply_link=job_data.get('job_apply_link', ''),
                        job_posted_at_datetime_utc=posted_date,
                        job_employment_type=job_data.get('job_employment_type'),
                        job_salary_currency=job_data.get('job_salary_currency'),
                        job_salary_period=job_data.get('job_salary_period'),
                        job_min_salary=job_data.get('job_min_salary'),
                        job_max_salary=job_data.get('job_max_salary'),
                        experience_level=experience_level
                    )
                    jobs.append(job)
                    
                except Exception as e:
                    logger.error(f"Error processing job data: {str(e)}")
                    continue
        
        return JobSearchResponse(
            jobs=jobs,
            total_jobs=len(jobs),
            page=1,
            per_page=len(jobs)
        )
    
    except Exception as e:
        logger.error(f"Error in search_jobs: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error searching jobs: {str(e)}")


@api_router.post("/populate-database")
async def populate_database(background_tasks: BackgroundTasks):
    """Populate database with Program Manager jobs for USA"""
    background_tasks.add_task(populate_jobs_background)
    return {"message": "Database population started in background"}


async def populate_jobs_background():
    """Background task to populate jobs database"""
    try:
        logger.info("Starting database population...")
        
        # Search for Program Manager jobs
        search_results = await jsearch_client.search_jobs(
            query="Program Manager",
            location="United States",
            num_pages=3  # Get multiple pages for better coverage
        )
        
        jobs_saved = 0
        if search_results.get('data'):
            for job_data in search_results['data']:
                try:
                    # Check if job already exists
                    existing_job = await db.jobs.find_one({"job_id": job_data.get('job_id')})
                    if existing_job:
                        continue
                    
                    # Classify experience level
                    experience_level = jsearch_client.classify_experience_level(
                        job_data.get('job_title', ''),
                        job_data.get('job_description', ''),
                        job_data.get('job_min_salary')
                    )
                    
                    # Only include mid to senior level jobs
                    if experience_level not in [ExperienceLevel.MID, ExperienceLevel.SENIOR]:
                        continue
                    
                    # Parse date
                    posted_date = None
                    if job_data.get('job_posted_at_datetime_utc'):
                        try:
                            posted_date = datetime.fromisoformat(job_data['job_posted_at_datetime_utc'].replace('Z', '+00:00'))
                        except:
                            posted_date = None
                    
                    job = Job(
                        job_id=job_data.get('job_id', ''),
                        job_title=job_data.get('job_title', ''),
                        employer_name=job_data.get('employer_name', ''),
                        job_description=job_data.get('job_description', ''),
                        job_city=job_data.get('job_city'),
                        job_state=job_data.get('job_state'),
                        job_country=job_data.get('job_country'),
                        job_apply_link=job_data.get('job_apply_link', ''),
                        job_posted_at_datetime_utc=posted_date,
                        job_employment_type=job_data.get('job_employment_type'),
                        job_salary_currency=job_data.get('job_salary_currency'),
                        job_salary_period=job_data.get('job_salary_period'),
                        job_min_salary=job_data.get('job_min_salary'),
                        job_max_salary=job_data.get('job_max_salary'),
                        experience_level=experience_level
                    )
                    
                    # Save to database
                    await db.jobs.insert_one(job.model_dump())
                    jobs_saved += 1
                    
                except Exception as e:
                    logger.error(f"Error processing job for database: {str(e)}")
                    continue
        
        logger.info(f"Database population completed. Saved {jobs_saved} jobs.")
        
    except Exception as e:
        logger.error(f"Error in populate_jobs_background: {str(e)}")


@api_router.get("/database-jobs", response_model=JobSearchResponse)
async def get_database_jobs(
    skip: int = 0, 
    limit: int = 20,
    experience_level: Optional[ExperienceLevel] = None,
    job_title: Optional[str] = None
):
    """Get jobs from database with filtering"""
    try:
        filter_query = {}
        
        if experience_level:
            filter_query["experience_level"] = experience_level.value
            
        if job_title:
            filter_query["job_title"] = {"$regex": job_title, "$options": "i"}
        
        jobs_cursor = db.jobs.find(filter_query).skip(skip).limit(limit).sort("created_at", -1)
        jobs_data = await jobs_cursor.to_list(length=limit)
        
        jobs = []
        for job_data in jobs_data:
            job = Job(**job_data)
            jobs.append(job)
        
        total_jobs = await db.jobs.count_documents(filter_query)
        
        return JobSearchResponse(
            jobs=jobs,
            total_jobs=total_jobs,
            page=skip // limit + 1,
            per_page=len(jobs)
        )
    
    except Exception as e:
        logger.error(f"Error getting database jobs: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting jobs: {str(e)}")


@api_router.get("/database-stats", response_model=DatabaseStats)
async def get_database_stats():
    """Get database statistics"""
    try:
        total_jobs = await db.jobs.count_documents({})
        
        # Get latest job creation date
        latest_job = await db.jobs.find_one(sort=[("created_at", -1)])
        last_updated = latest_job.get("created_at") if latest_job else None
        
        return DatabaseStats(
            total_jobs=total_jobs,
            last_updated=last_updated
        )
    
    except Exception as e:
        logger.error(f"Error getting database stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting stats: {str(e)}")


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()