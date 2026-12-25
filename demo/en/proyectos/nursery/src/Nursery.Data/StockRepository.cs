using System.Data;
using Microsoft.Data.Sqlite;

namespace Nursery.Data
{
    public sealed class StockRepository
    {
        private readonly string connectionString;

        public StockRepository(string connectionString)
        {
            this.connectionString = connectionString;
        }

        public bool DeductStock(int plantId, int quantity, string reason)
        {
            using var connection = new SqliteConnection(connectionString);
            connection.Open();
            using var transaction = connection.BeginTransaction(IsolationLevel.Serializable);
            var deduct = connection.CreateCommand();
            deduct.Transaction = transaction;
            deduct.CommandText = "UPDATE stock_plants SET quantity = quantity - $q WHERE id = $id AND quantity >= $q";
            deduct.Parameters.AddWithValue("$q", quantity);
            deduct.Parameters.AddWithValue("$id", plantId);
            if (deduct.ExecuteNonQuery() == 0)
            {
                transaction.Rollback();
                return false;
            }
            var movement = connection.CreateCommand();
            movement.Transaction = transaction;
            movement.CommandText = "INSERT INTO stock_movements (plant_id, quantity, reason) VALUES ($id, -$q, $r)";
            movement.Parameters.AddWithValue("$id", plantId);
            movement.Parameters.AddWithValue("$q", quantity);
            movement.Parameters.AddWithValue("$r", reason);
            movement.ExecuteNonQuery();
            transaction.Commit();
            return true;
        }

        public int StockOf(int plantId)
        {
            using var connection = new SqliteConnection(connectionString);
            connection.Open();
            var query = connection.CreateCommand();
            query.CommandText = "SELECT quantity FROM stock_plants WHERE id = $id";
            query.Parameters.AddWithValue("$id", plantId);
            return System.Convert.ToInt32(query.ExecuteScalar() ?? 0);
        }
    }
}
