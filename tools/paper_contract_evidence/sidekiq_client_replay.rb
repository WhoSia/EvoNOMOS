# Source-excerpt integration witness, not full Sidekiq/Rack application.
require 'json'
require 'erb'
require 'digest'
source = ARGV.fetch(0)
bytes = File.binread(source)
raise 'runner blob mismatch' unless Digest::SHA1.hexdigest("blob #{bytes.bytesize}\0" + bytes) == '1d9e893626020618072ebcf5a7ad87f8529bad4c'
# Load only the historical and candidate implementation definitions.
eval(bytes.split("class ToS\n", 2).fetch(0), TOPLEVEL_BINDING, source)
module Rack; end
class Client
  def h(text)
    ::Rack::Utils.escape_html(text)
  rescue ArgumentError => e
    raise unless e.message.eql?("invalid byte sequence in UTF-8")
    text.encode!("UTF-16", "UTF-8", invalid: :replace, replace: "").encode!("UTF-8", "UTF-16")
    retry
  end
  def render(values)
    @retry = {'error_class'=>values[0], 'error_message'=>values[1]}
    ERB.new('<code><%= h @retry[\'error_class\'] %></code><td><%= h(@retry[\'error_message\']) %></td>').result(binding)
  end
end
inputs = [nil, 'normal', 123, false].product([nil, 'normal', 123, false])
rows = {old:Old, direct:Direct, restored:Restored, wrapper:Wrapper, nil_fallback:NilFallback}.to_h do |name, impl|
  Rack.send(:remove_const, :Utils) if Rack.const_defined?(:Utils, false)
  Rack.const_set(:Utils, impl)
  [name, inputs.map do |pair|
    begin
      {input:pair, rendered:Client.new.render(pair)}
    rescue StandardError => e
      {input:pair, error:e.class.name}
    end
  end]
end
summary = rows.transform_values do |rs|
  {completed:rs.count{|r| r.key?(:rendered)}, exact_old:rs.zip(rows[:old]).count{|a,b|a==b}}
end
raise 'unexpected old failure' unless summary[:old][:completed] == 16
raise 'unexpected restoration failure' unless summary[:restored][:exact_old] == 16
puts JSON.pretty_generate({ruby:RUBY_VERSION, erb:ERB.version, summary:summary, rows:rows})
