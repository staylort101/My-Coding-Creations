import React, { useState, useEffect } from "react";
import "./App.css";
import axios from "axios";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "./components/ui/card";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Badge } from "./components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./components/ui/select";
import { Search, Briefcase, MapPin, DollarSign, Clock, ExternalLink, Database, TrendingUp } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const App = () => {
  const [searchQuery, setSearchQuery] = useState("Program Manager");
  const [location, setLocation] = useState("United States");
  const [experienceLevel, setExperienceLevel] = useState("all");
  const [employmentType, setEmploymentType] = useState("all");
  const [jobs, setJobs] = useState([]);
  const [databaseJobs, setDatabaseJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [databaseLoading, setDatabaseLoading] = useState(false);
  const [stats, setStats] = useState({ total_jobs: 0, last_updated: null });
  const [populatingDB, setPopulatingDB] = useState(false);
  const [activeTab, setActiveTab] = useState("search");

  useEffect(() => {
    loadDatabaseStats();
    loadDatabaseJobs();
  }, []);

  const loadDatabaseStats = async () => {
    try {
      const response = await axios.get(`${API}/database-stats`);
      setStats(response.data);
    } catch (error) {
      console.error("Error loading database stats:", error);
    }
  };

  const loadDatabaseJobs = async () => {
    try {
      setDatabaseLoading(true);
      const response = await axios.get(`${API}/database-jobs?limit=20`);
      setDatabaseJobs(response.data.jobs);
    } catch (error) {
      console.error("Error loading database jobs:", error);
    } finally {
      setDatabaseLoading(false);
    }
  };

  const searchJobs = async () => {
    try {
      setLoading(true);
      const response = await axios.post(`${API}/search-jobs`, {
        job_title: searchQuery,
        location: location,
        experience_level: experienceLevel === "all" ? null : experienceLevel || null,
        employment_type: employmentType === "all" ? null : employmentType || null,
        num_pages: 1
      });
      setJobs(response.data.jobs);
    } catch (error) {
      console.error("Error searching jobs:", error);
      alert("Error searching jobs. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const populateDatabase = async () => {
    try {
      setPopulatingDB(true);
      await axios.post(`${API}/populate-database`);
      alert("Database population started! This will take a few minutes. Check the Database tab to see results.");
      
      // Refresh stats after a short delay
      setTimeout(() => {
        loadDatabaseStats();
        loadDatabaseJobs();
      }, 5000);
    } catch (error) {
      console.error("Error populating database:", error);
      alert("Error populating database. Please try again.");
    } finally {
      setPopulatingDB(false);
    }
  };

  const formatSalary = (min, max, currency = "USD", period = "year") => {
    if (!min && !max) return "Salary not specified";
    
    const formatter = new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: currency || 'USD',
      minimumFractionDigits: 0,
      maximumFractionDigits: 0
    });
    
    if (min && max) {
      return `${formatter.format(min)} - ${formatter.format(max)} per ${period}`;
    } else if (min) {
      return `${formatter.format(min)}+ per ${period}`;
    } else {
      return `Up to ${formatter.format(max)} per ${period}`;
    }
  };

  const getExperienceBadgeColor = (level) => {
    switch (level) {
      case "entry": return "bg-green-100 text-green-800";
      case "mid": return "bg-blue-100 text-blue-800";
      case "senior": return "bg-purple-100 text-purple-800";
      case "executive": return "bg-red-100 text-red-800";
      default: return "bg-gray-100 text-gray-800";
    }
  };

  const JobCard = ({ job }) => (
    <Card className="hover:shadow-lg transition-shadow duration-200 border-l-4 border-l-blue-500">
      <CardHeader>
        <div className="flex justify-between items-start">
          <div className="flex-1">
            <CardTitle className="text-lg font-semibold text-gray-900 mb-1">
              {job.job_title}
            </CardTitle>
            <CardDescription className="text-gray-600 font-medium">
              {job.employer_name}
            </CardDescription>
          </div>
          <Badge className={getExperienceBadgeColor(job.experience_level)}>
            {job.experience_level?.charAt(0).toUpperCase() + job.experience_level?.slice(1) || "Not specified"}
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div className="flex items-center text-sm text-gray-600">
            <MapPin className="h-4 w-4 mr-2" />
            {job.job_city && job.job_state ? `${job.job_city}, ${job.job_state}` : job.job_country || "Location not specified"}
          </div>
          
          {(job.job_min_salary || job.job_max_salary) && (
            <div className="flex items-center text-sm text-gray-600">
              <DollarSign className="h-4 w-4 mr-2" />
              {formatSalary(job.job_min_salary, job.job_max_salary, job.job_salary_currency, job.job_salary_period)}
            </div>
          )}
          
          {job.job_employment_type && (
            <div className="flex items-center text-sm text-gray-600">
              <Briefcase className="h-4 w-4 mr-2" />
              {job.job_employment_type}
            </div>
          )}
          
          {job.job_posted_at_datetime_utc && (
            <div className="flex items-center text-sm text-gray-600">
              <Clock className="h-4 w-4 mr-2" />
              Posted: {new Date(job.job_posted_at_datetime_utc).toLocaleDateString()}
            </div>
          )}
          
          <div className="pt-2">
            <p className="text-sm text-gray-700 line-clamp-3">
              {job.job_description?.substring(0, 200)}...
            </p>
          </div>
          
          <div className="pt-3">
            <Button 
              className="w-full bg-blue-600 hover:bg-blue-700 text-white"
              onClick={() => window.open(job.job_apply_link, '_blank')}
            >
              <ExternalLink className="h-4 w-4 mr-2" />
              Apply Now
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="flex items-center space-x-3">
            <div className="bg-blue-600 p-2 rounded-lg">
              <Search className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Job Scraper</h1>
              <p className="text-gray-600">Find your next opportunity with real-time job data</p>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full grid-cols-2 max-w-md">
            <TabsTrigger value="search" className="flex items-center space-x-2">
              <Search className="h-4 w-4" />
              <span>Live Search</span>
            </TabsTrigger>
            <TabsTrigger value="database" className="flex items-center space-x-2">
              <Database className="h-4 w-4" />
              <span>Database ({stats.total_jobs})</span>
            </TabsTrigger>
          </TabsList>

          {/* Live Search Tab */}
          <TabsContent value="search" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  <Search className="h-5 w-5" />
                  <span>Search Jobs in Real-Time</span>
                </CardTitle>
                <CardDescription>
                  Search jobs directly from multiple job boards using our JSearch API integration
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
                  <div className="lg:col-span-2">
                    <label className="block text-sm font-medium text-gray-700 mb-2">Job Title</label>
                    <Input
                      placeholder="e.g., Program Manager"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Location</label>
                    <Input
                      placeholder="United States"
                      value={location}
                      onChange={(e) => setLocation(e.target.value)}
                    />
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Experience Level</label>
                    <Select value={experienceLevel} onValueChange={setExperienceLevel}>
                      <SelectTrigger>
                        <SelectValue placeholder="Any Level" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">Any Level</SelectItem>
                        <SelectItem value="entry">Entry Level</SelectItem>
                        <SelectItem value="mid">Mid Level</SelectItem>
                        <SelectItem value="senior">Senior Level</SelectItem>
                        <SelectItem value="executive">Executive</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Employment Type</label>
                    <Select value={employmentType} onValueChange={setEmploymentType}>
                      <SelectTrigger>
                        <SelectValue placeholder="Any Type" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">Any Type</SelectItem>
                        <SelectItem value="FULLTIME">Full Time</SelectItem>
                        <SelectItem value="PARTTIME">Part Time</SelectItem>
                        <SelectItem value="CONTRACTOR">Contract</SelectItem>
                        <SelectItem value="INTERN">Internship</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                
                <div className="mt-4">
                  <Button 
                    onClick={searchJobs} 
                    disabled={loading || !searchQuery.trim()}
                    className="bg-blue-600 hover:bg-blue-700 text-white px-8"
                  >
                    {loading ? (
                      <>
                        <div className="animate-spin h-4 w-4 mr-2 border-2 border-white border-t-transparent rounded-full" />
                        Searching...
                      </>
                    ) : (
                      <>
                        <Search className="h-4 w-4 mr-2" />
                        Search Jobs
                      </>
                    )}
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Search Results */}
            {jobs.length > 0 && (
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-xl font-semibold text-gray-900">
                    Search Results ({jobs.length} jobs found)
                  </h2>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {jobs.map((job) => (
                    <JobCard key={job.id} job={job} />
                  ))}
                </div>
              </div>
            )}
          </TabsContent>

          {/* Database Tab */}
          <TabsContent value="database" className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center space-x-2">
                    <Database className="h-5 w-5" />
                    <span>Total Jobs</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-3xl font-bold text-blue-600">{stats.total_jobs}</p>
                </CardContent>
              </Card>
              
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base flex items-center space-x-2">
                    <Clock className="h-5 w-5" />
                    <span>Last Updated</span>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-gray-600">
                    {stats.last_updated 
                      ? new Date(stats.last_updated).toLocaleDateString() 
                      : "Never"
                    }
                  </p>
                </CardContent>
              </Card>
              
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">Actions</CardTitle>
                </CardHeader>
                <CardContent>
                  <Button 
                    onClick={populateDatabase} 
                    disabled={populatingDB}
                    className="w-full bg-green-600 hover:bg-green-700 text-white"
                  >
                    {populatingDB ? (
                      <>
                        <div className="animate-spin h-4 w-4 mr-2 border-2 border-white border-t-transparent rounded-full" />
                        Populating...
                      </>
                    ) : (
                      <>
                        <TrendingUp className="h-4 w-4 mr-2" />
                        Populate Database
                      </>
                    )}
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Database Jobs */}
            <Card>
              <CardHeader>
                <CardTitle>Pre-populated Program Manager Jobs (Mid-Senior Level)</CardTitle>
                <CardDescription>
                  These jobs are automatically curated and stored in our database for faster access
                </CardDescription>
              </CardHeader>
              <CardContent>
                {databaseLoading ? (
                  <div className="flex justify-center items-center py-8">
                    <div className="animate-spin h-8 w-8 border-2 border-blue-600 border-t-transparent rounded-full" />
                  </div>
                ) : databaseJobs.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {databaseJobs.map((job) => (
                      <JobCard key={job.id} job={job} />
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <Database className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                    <p className="text-gray-500">No jobs in database yet. Click "Populate Database" to get started.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

export default App;