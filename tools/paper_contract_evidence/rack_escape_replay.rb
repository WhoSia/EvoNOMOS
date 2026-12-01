require 'json'
require 'cgi/escape'
require 'erb'
module Old
  module_function
  ESCAPE_HTML = {"&" => "&amp;", "<" => "&lt;", ">" => "&gt;", "'" => "&#x27;", '"' => "&quot;"}
  ESCAPE_HTML_PATTERN = Regexp.union(*ESCAPE_HTML.keys)
  def escape_html(string)
    string.to_s.gsub(ESCAPE_HTML_PATTERN, ESCAPE_HTML)
  end
end
module Direct
  module_function
  define_method(:escape_html, CGI.method(:escapeHTML))
end
module Restored
  module_function
  if defined?(ERB::Escape) && ERB::Escape.instance_method(:html_escape)
    define_method(:escape_html, ERB::Escape.instance_method(:html_escape))
  else
    require 'cgi/escape'
    def escape_html(string)
      CGI.escapeHTML(string.to_s)
    end
  end
end
module Wrapper
  module_function
  def escape_html(string)
    CGI.escapeHTML(string.to_s)
  end
end
module NilFallback
  module_function
  def escape_html(string)
    CGI.escapeHTML(string || "")
  end
end
class ToS
  def to_s; '<custom>'; end
end
class ToStr
  def to_s; '<via_s>'; end
  def to_str; '<via_str>'; end
end
class SubString < String; end
arms={old:Old,direct:Direct,restored:Restored,wrapper:Wrapper,nil_fallback:NilFallback}
inputs={plain:'hello',ampersand:'a&b',angle:'<x>',apostrophe:"a'b",doublequote:'a"b',unicode:'☃ 한글',empty:'',nil:nil,integer:123,false:false,symbol: :hello,object_to_s:ToS.new,object_to_str:ToStr.new,string_subclass:SubString.new('<x>')}
rows=arms.to_h do |name,mod|
  [name, inputs.to_h do |key,x|
    begin
      y=mod.escape_html(x)
      [key,{value:y,klass:y.class.name}]
    rescue StandardError=>e
      [key,{error:e.class.name}]
    end
  end]
end
norm=lambda{|r|r.key?(:value) ? r.merge(value:r[:value].gsub('&#x27;','&#39;')) : r}
string_keys=[:plain,:ampersand,:angle,:apostrophe,:doublequote,:unicode,:empty,:string_subclass]
contracts=rows.to_h do |name,rs|
  eq=lambda{|k|rs[k]==rows[:old][k]}
  ne=lambda{|k|norm.call(rs[k])==norm.call(rows[:old][k])}
  [name,{string_exact:string_keys.count{|k|eq.call(k)},string_normalized:string_keys.count{|k|ne.call(k)},broad_normalized:inputs.keys.count{|k|ne.call(k)}}]
end
# Timing only for common string domain, not a cross-workload performance estimate.
rng=Random.new(20261201); strings=string_keys.map{|k|inputs[k]}; timings=arms.keys.to_h{|a|[a,[]]}
7.times do
  arms.keys.shuffle(random:rng).each do |a|
    m=arms[a]; 2000.times{strings.each{|s|m.escape_html(s)}}
    t=Process.clock_gettime(Process::CLOCK_MONOTONIC)
    10000.times{strings.each{|s|m.escape_html(s)}}
    timings[a] << (Process.clock_gettime(Process::CLOCK_MONOTONIC)-t)
  end
end
medians=timings.transform_values{|xs|xs.sort[3]}
choices={string_exact:8,string_normalized:8,broad_normalized:14}.to_h do |c,n|
  eligible=arms.keys.reject{|a|a==:old}.select{|a|contracts[a][c]==n}
  [c,{eligible:eligible,best_by_sample_median:eligible.min_by{|a|medians[a]}}]
end
result={ruby:RUBY_VERSION,erb:ERB.version,restored_branch:defined?(ERB::Escape) ? 'ERB::Escape' : 'CGI fallback',scope:'method excerpts, not full Rack checkout; class+value or error class; only numeric apostrophe normalization; performance common string inputs',rows:rows,contracts:contracts,seconds_80000_calls:timings,median_seconds:medians,choices:choices}
File.write(File.join(__dir__,'results.json'),JSON.pretty_generate(result)+"\n")
puts JSON.pretty_generate(result.reject{|k,v| k==:rows || k==:seconds_80000_calls})
