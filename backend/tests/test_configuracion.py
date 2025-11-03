import pytest
from unittest.mock import AsyncMock, Mock
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.configuracion import Configuracion
from app.schemas.configuracion import ConfiguracionUpdate
from app.use_cases.configuracion_use_cases import ConfiguracionUseCases
from app.infrastructure.repositories.configuracion_repository_impl import ConfiguracionRepositoryImpl


class TestConfiguracionUseCases:
    """Tests para casos de uso de configuración"""

    @pytest.fixture
    def mock_repo(self):
        return AsyncMock()

    @pytest.fixture
    def use_cases(self, mock_repo):
        return ConfiguracionUseCases(mock_repo)

    @pytest.mark.asyncio
    async def test_get_configuracion_existing(self, use_cases, mock_repo):
        """Test: obtener configuración existente"""
        # Arrange
        expected_config = Configuracion(
            id=1,
            nombre_empresa="Test Company",
            moneda="GTQ"
        )
        mock_repo.get_single.return_value = expected_config

        # Act
        result = await use_cases.get_configuracion()

        # Assert
        assert result == expected_config
        mock_repo.get_single.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_configuracion_not_existing(self, use_cases, mock_repo):
        """Test: crear configuración si no existe"""
        # Arrange
        mock_repo.get_single.side_effect = [None, Configuracion(id=1, nombre_empresa="CompraFácil INSSA")]

        # Act
        result = await use_cases.get_configuracion()

        # Assert
        assert result.nombre_empresa == "CompraFácil INSSA"
        mock_repo.ensure_seed.assert_called_once()
        assert mock_repo.get_single.call_count == 2

    @pytest.mark.asyncio
    async def test_get_configuracion_fallback_on_error(self, use_cases, mock_repo):
        """Test: fallback cuando hay error en BD"""
        # Arrange
        mock_repo.get_single.side_effect = Exception("Database error")

        # Act
        result = await use_cases.get_configuracion()

        # Assert
        assert result.nombre_empresa == "CompraFácil INSSA"
        assert result.id == 1

    @pytest.mark.asyncio
    async def test_update_configuracion(self, use_cases, mock_repo):
        """Test: actualizar configuración"""
        # Arrange
        update_data = ConfiguracionUpdate(
            nombre_empresa="Updated Company",
            color_primario="#FF0000"
        )
        expected_result = Configuracion(
            id=1,
            nombre_empresa="Updated Company",
            color_primario="#FF0000"
        )
        mock_repo.update.return_value = expected_result

        # Act
        result = await use_cases.update_configuracion(update_data)

        # Assert
        assert result == expected_result
        mock_repo.ensure_seed.assert_called_once()
        mock_repo.update.assert_called_once_with(update_data)


class TestConfiguracionSchemas:
    """Tests para validación de esquemas Pydantic"""

    def test_configuracion_update_valid_email(self):
        """Test: validación correcta de email"""
        data = ConfiguracionUpdate(correo="test@example.com")
        assert data.correo == "test@example.com"

    def test_configuracion_update_invalid_email(self):
        """Test: validación incorrecta de email"""
        with pytest.raises(ValueError, match="Formato de email inválido"):
            ConfiguracionUpdate(correo="invalid-email")

    def test_configuracion_update_valid_color(self):
        """Test: validación correcta de color hexadecimal"""
        data = ConfiguracionUpdate(color_primario="#FF0000")
        assert data.color_primario == "#FF0000"

    def test_configuracion_update_invalid_color(self):
        """Test: validación incorrecta de color"""
        with pytest.raises(ValueError, match="Color debe estar en formato hexadecimal"):
            ConfiguracionUpdate(color_primario="invalid-color")

    def test_configuracion_update_color_without_hash(self):
        """Test: agregar # automáticamente a colores"""
        data = ConfiguracionUpdate(color_primario="FF0000")
        assert data.color_primario == "#FF0000"

    def test_configuracion_update_valid_url(self):
        """Test: validación correcta de URL"""
        data = ConfiguracionUpdate(logo_url="https://example.com/logo.png")
        assert data.logo_url == "https://example.com/logo.png"

    def test_configuracion_update_invalid_url(self):
        """Test: validación incorrecta de URL"""
        with pytest.raises(ValueError, match="URL debe comenzar con http://"):
            ConfiguracionUpdate(logo_url="invalid-url")

    def test_configuracion_update_valid_currency(self):
        """Test: validación correcta de moneda"""
        data = ConfiguracionUpdate(moneda="USD")
        assert data.moneda == "USD"

    def test_configuracion_update_invalid_currency(self):
        """Test: validación incorrecta de moneda"""
        with pytest.raises(ValueError, match="Moneda debe ser una de"):
            ConfiguracionUpdate(moneda="INVALID")

    def test_configuracion_update_currency_case_insensitive(self):
        """Test: moneda case insensitive"""
        data = ConfiguracionUpdate(moneda="usd")
        assert data.moneda == "USD"


class TestConfiguracionEntity:
    """Tests para la entidad de dominio"""

    def test_configuracion_creation(self):
        """Test: creación básica de configuración"""
        config = Configuracion(
            id=1,
            nombre_empresa="Test Company",
            moneda="GTQ"
        )
        assert config.id == 1
        assert config.nombre_empresa == "Test Company"
        assert config.moneda == "GTQ"

    def test_configuracion_equality(self):
        """Test: comparación de configuraciones"""
        config1 = Configuracion(id=1, nombre_empresa="Test")
        config2 = Configuracion(id=1, nombre_empresa="Test")
        config3 = Configuracion(id=2, nombre_empresa="Test")

        assert config1 == config2
        assert config1 != config3

    def test_configuracion_repr(self):
        """Test: representación string de configuración"""
        config = Configuracion(id=1, nombre_empresa="Test Company")
        assert "Test Company" in repr(config)
        assert "id=1" in repr(config)


@pytest.mark.asyncio
async def test_configuracion_repository_integration():
    """Test: integración básica del repositorio (requiere BD de test)"""
    # Este test requeriría configuración de BD de prueba
    # Por ahora solo verificamos que la clase se puede instanciar
    mock_session = Mock(spec=AsyncSession)
    repo = ConfiguracionRepositoryImpl(mock_session)
    assert repo is not None
    assert repo.session == mock_session